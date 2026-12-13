"""Đăng ký giọng mẫu cho nhân vật: chuẩn hóa âm thanh + trích xuất đặc trưng (extract_se)."""
import os
import shutil
import uuid
from pathlib import Path

from fastapi.concurrency import run_in_threadpool

from app.core.config import get_settings
from app.services import audio
from app.services.errors import VoiceError
from app.services.voice_engine import get_engine


async def register_voice_sample(character_id: int, upload_path: Path) -> str:
    """Xử lý file tải lên; trả về đường dẫn tương đối (so với data_dir) của giọng mẫu đã chuẩn hóa.

    Mọi bước làm trong thư mục tạm, chỉ khi thành công mới thay thế giọng cũ (nếu có).
    """
    settings = get_settings()
    engine = get_engine()

    work = settings.data_dir / 'tmp' / f'voice_{uuid.uuid4().hex}'
    work.mkdir(parents=True, exist_ok=True)
    try:
        reference = work / 'reference.wav'
        await run_in_threadpool(audio.to_wav_22k_mono, upload_path, reference, settings.voice_max_seconds)

        duration = await run_in_threadpool(audio.duration_seconds, reference)
        if duration < settings.voice_min_seconds:
            raise VoiceError(
                422,
                f'Giọng mẫu quá ngắn ({duration:.1f}s). Cần tối thiểu {settings.voice_min_seconds:.0f}s, '
                'tốt nhất 6–30 giây giọng rõ, một người nói, ít tạp âm.',
            )

        se = work / 'se.pth'
        await engine.run(engine.extract_se, reference, se)
        if not se.exists():
            raise VoiceError(500, 'Không tạo được file đặc trưng giọng (se.pth).')

        final_dir = settings.data_dir / 'voices' / str(character_id)
        final_dir.mkdir(parents=True, exist_ok=True)
        os.replace(reference, final_dir / 'reference.wav')
        os.replace(se, final_dir / 'se.pth')
        return f'voices/{character_id}/reference.wav'
    finally:
        shutil.rmtree(work, ignore_errors=True)
