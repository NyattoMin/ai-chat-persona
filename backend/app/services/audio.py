"""Tiền xử lý âm thanh bằng ffmpeg."""
import subprocess
from pathlib import Path

from app.services.errors import VoiceError


def to_wav_22k_mono(src: Path, dst: Path, max_seconds: int) -> None:
    """Chuẩn hóa mọi định dạng (wav/mp3/m4a) về WAV 22050Hz mono, cắt tối đa max_seconds."""
    cmd = [
        'ffmpeg', '-y', '-v', 'error',
        '-i', str(src),
        '-vn', '-t', str(max_seconds),
        '-ac', '1', '-ar', '22050', '-c:a', 'pcm_s16le',
        str(dst),
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    except FileNotFoundError:
        raise VoiceError(500, 'Thiếu ffmpeg trong container backend.')
    except subprocess.TimeoutExpired:
        raise VoiceError(422, 'Xử lý file âm thanh quá lâu, hãy thử file ngắn hơn.')
    if proc.returncode != 0 or not dst.exists():
        raise VoiceError(422, 'Không đọc được file âm thanh (file hỏng hoặc sai định dạng).')


def duration_seconds(path: Path) -> float:
    import soundfile as sf

    return float(sf.info(str(path)).duration)
