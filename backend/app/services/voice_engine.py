"""Động cơ giọng nói: MeloTTS (giọng nền) + OpenVoice v2 (chuyển âm sắc).

- Thư viện nặng (torch, melo, openvoice) chỉ được import khi cần, nên API khởi động nhanh
  và /chat vẫn hoạt động ngay cả khi phần giọng nói chưa cài xong.
- Mọi tác vụ suy luận chạy tuần tự trên MỘT thread riêng (CPU yếu, tránh tranh chấp RAM/CPU).
- Model nạp lười (lần dùng đầu chậm) rồi giữ trong RAM.
"""
import asyncio
import functools
import importlib.util
import logging
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.core.config import Settings, get_settings
from app.services.errors import VoiceError

log = logging.getLogger('app.voice')


class VoiceEngine:
    def __init__(self, settings: Settings):
        self._s = settings
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix='voice')
        self._load_lock = threading.Lock()
        self._melo: dict[str, Any] = {}
        self._converter: Any = None
        self._source_se: dict[str, Any] = {}
        self._target_se: dict[tuple, Any] = {}

    # ------------------------------------------------------------------ chạy nền
    async def run(self, fn, /, *args, **kwargs):
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(self._executor, functools.partial(fn, *args, **kwargs))

    def shutdown(self) -> None:
        self._executor.shutdown(wait=False, cancel_futures=True)

    # ------------------------------------------------------------------ nạp model
    def _torch(self):
        import torch

        torch.set_num_threads(self._s.torch_threads)
        return torch

    def _get_converter(self):
        with self._load_lock:
            if self._converter is not None:
                return self._converter
            ckpt = self._s.openvoice_ckpt_dir / 'converter'
            cfg, pth = ckpt / 'config.json', ckpt / 'checkpoint.pth'
            if not cfg.exists() or not pth.exists():
                raise VoiceError(
                    503,
                    f'Thiếu checkpoint OpenVoice v2 tại {ckpt} (cần config.json và checkpoint.pth). '
                    'Hãy tải checkpoints_v2 vào thư mục OpenVoice đã mount.',
                )
            try:
                from openvoice.api import ToneColorConverter
            except Exception as exc:
                raise VoiceError(
                    503,
                    f'Không import được OpenVoice ({exc.__class__.__name__}: {exc}). '
                    'Kiểm tra PYTHONPATH=/openvoice và biến OPENVOICE_PATH trong .env.',
                )
            try:
                conv = self._build_converter(ToneColorConverter, cfg)
                conv.load_ckpt(str(pth))
            except Exception as exc:
                log.exception('Không nạp được ToneColorConverter')
                raise VoiceError(503, f'Không nạp được ToneColorConverter: {exc.__class__.__name__}: {exc}')
            self._converter = conv
            return conv

    def _build_converter(self, converter_cls, cfg: Path):
        """Tạo ToneColorConverter KHÔNG dùng watermark (bỏ wavmark: nặng và đã loại khỏi requirements).

        Một số phiên bản OpenVoice không nhận tham số enable_watermark (báo TypeError từ
        OpenVoiceBaseClass.__init__), nên có đường dự phòng tự dựng đối tượng tương đương.
        """
        device = self._s.tts_device
        try:
            return converter_cls(str(cfg), device=device, enable_watermark=False)
        except TypeError as exc:
            if 'enable_watermark' not in str(exc):
                raise
        # Bản OpenVoice cũ: bỏ qua __init__ của ToneColorConverter (nó đòi import wavmark),
        # chỉ chạy phần khởi tạo của lớp cơ sở rồi tự đặt các thuộc tính còn lại.
        from openvoice.api import OpenVoiceBaseClass

        conv = converter_cls.__new__(converter_cls)
        OpenVoiceBaseClass.__init__(conv, str(cfg), device=device)
        conv.watermark_model = None  # add_watermark() trả nguyên âm thanh khi watermark_model là None
        conv.version = getattr(conv.hps, '_version_', 'v1')
        return conv

    def _get_melo(self, language: str):
        with self._load_lock:
            model = self._melo.get(language)
            if model is not None:
                return model
            try:
                from melo.api import TTS
            except Exception as exc:
                raise VoiceError(503, f'Không import được MeloTTS ({exc.__class__.__name__}: {exc}).')
            try:
                # Lần đầu sẽ tải checkpoint + BERT từ Hugging Face (lưu vào HF_HOME)
                model = TTS(language=language, device=self._s.tts_device)
            except Exception as exc:
                log.exception('Không nạp được MeloTTS %s', language)
                raise VoiceError(503, f'Không nạp được MeloTTS ({language}): {exc.__class__.__name__}: {exc}')
            self._melo[language] = model
            return model

    def _get_source_se(self, speaker_key: str):
        key = speaker_key.lower().replace('_', '-')   # EN_INDIA -> en-india
        cached = self._source_se.get(key)
        if cached is not None:
            return cached
        path = self._s.openvoice_ckpt_dir / 'base_speakers' / 'ses' / f'{key}.pth'
        if not path.exists():
            raise VoiceError(503, f'Thiếu file đặc trưng giọng nền: {path}')
        se = self._torch().load(str(path), map_location=self._s.tts_device)
        self._source_se[key] = se
        return se

    def _get_target_se(self, path: Path):
        key = (str(path), path.stat().st_mtime_ns)    # đổi giọng mẫu -> mtime đổi -> nạp lại
        se = self._target_se.get(key)
        if se is None:
            se = self._torch().load(str(path), map_location=self._s.tts_device)
            if len(self._target_se) >= 16:
                self._target_se.clear()
            self._target_se[key] = se
        return se

    # ------------------------------------------------------------------ tác vụ (chạy trong thread riêng)
    def extract_se(self, wav_path: Path, se_path: Path) -> None:
        """Trích xuất đặc trưng âm sắc từ giọng mẫu và lưu ra se_path."""
        try:
            self._torch()
            converter = self._get_converter()
            converter.extract_se([str(wav_path)], se_save_path=str(se_path))
        except VoiceError:
            raise
        except Exception as exc:
            log.exception('extract_se lỗi')
            raise VoiceError(422, f'Không trích xuất được đặc trưng giọng từ file mẫu: {exc.__class__.__name__}: {exc}')

    def synthesize(
        self,
        *,
        text: str,
        language: str,
        speaker_key: str,
        speed: float,
        target_se_path: Path | None,
        out_path: Path,
    ) -> None:
        """Tạo file WAV. target_se_path = None -> dùng giọng nền; có -> chuyển sang âm sắc mẫu."""
        try:
            self._torch()
            melo = self._get_melo(language)
            speakers = melo.hps.data.spk2id
            if speaker_key not in list(speakers.keys()):
                raise VoiceError(
                    422, f"speaker_key '{speaker_key}' không có trong model {language}: {list(speakers.keys())}"
                )
            speaker_id = speakers[speaker_key]
            out_path.parent.mkdir(parents=True, exist_ok=True)

            if target_se_path is None:
                melo.tts_to_file(text, speaker_id, str(out_path), speed=speed)
                return

            converter = self._get_converter()
            source_se = self._get_source_se(speaker_key)
            target_se = self._get_target_se(target_se_path)
            with tempfile.TemporaryDirectory(dir=out_path.parent) as td:
                base_wav = Path(td) / 'base.wav'
                melo.tts_to_file(text, speaker_id, str(base_wav), speed=speed)
                converter.convert(
                    audio_src_path=str(base_wav),
                    src_se=source_se,
                    tgt_se=target_se,
                    output_path=str(out_path),
                    tau=self._s.openvoice_tau,
                    message='default',
                )
        except VoiceError:
            raise
        except Exception as exc:
            log.exception('synthesize lỗi')
            raise VoiceError(500, f'Lỗi khi tổng hợp giọng nói: {exc.__class__.__name__}: {exc}')

    # ------------------------------------------------------------------ chẩn đoán
    def status(self) -> dict:
        ckpt = self._s.openvoice_ckpt_dir
        return {
            'device': self._s.tts_device,
            'openvoice_root': str(self._s.openvoice_root),
            'openvoice_root_exists': self._s.openvoice_root.exists(),
            'openvoice_importable': importlib.util.find_spec('openvoice') is not None,
            'melo_importable': importlib.util.find_spec('melo') is not None,
            'converter_checkpoint_exists': (ckpt / 'converter' / 'checkpoint.pth').exists(),
            'base_speaker_ses_exists': (ckpt / 'base_speakers' / 'ses').exists(),
            'converter_loaded': self._converter is not None,
            'melo_loaded_languages': sorted(self._melo.keys()),
        }


@lru_cache
def get_engine() -> VoiceEngine:
    return VoiceEngine(get_settings())