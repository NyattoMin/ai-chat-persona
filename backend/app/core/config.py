"""Cấu hình đọc từ biến môi trường (đặt trong docker-compose.yml hoặc .env)."""
import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, default))
    except ValueError:
        return default


def _float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, default))
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    # --- LLM / Ollama
    ollama_base_url: str
    default_model: str
    num_thread: int
    num_ctx: int
    request_timeout: float
    max_history: int
    max_history_chars: int
    # --- Web / lưu trữ
    cors_origins: list[str]
    data_dir: Path
    database_url: str
    # --- Giọng nói (MeloTTS + OpenVoice)
    openvoice_root: Path
    openvoice_ckpt_dir: Path
    torch_threads: int
    tts_device: str
    tts_max_chars: int
    openvoice_tau: float
    voice_max_upload_mb: int
    voice_min_seconds: float
    voice_max_seconds: int


@lru_cache
def get_settings() -> Settings:
    origins = os.getenv('CORS_ORIGINS', 'http://localhost:3000,http://127.0.0.1:3000')
    # Trong container: /app/data (nằm trong bind mount ./backend nên còn nguyên khi xóa container)
    data_dir = Path(os.getenv('DATA_DIR', './data')).resolve()
    openvoice_root = Path(os.getenv('OPENVOICE_ROOT', '/openvoice'))
    return Settings(
        ollama_base_url=os.getenv('OLLAMA_BASE_URL', 'http://host.docker.internal:11434').rstrip('/'),
        default_model=os.getenv('DEFAULT_MODEL', 'qwen2.5:3b-instruct-q4_K_M'),
        # Ollama chỉ dùng đúng số luồng này nếu truyền vào options.num_thread
        num_thread=_int('OLLAMA_NUM_THREAD', _int('TORCH_NUM_THREADS', 4)),
        num_ctx=_int('OLLAMA_NUM_CTX', 4096),
        # CPU chạy chậm nên timeout dài (giây)
        request_timeout=_float('OLLAMA_TIMEOUT', 300),
        # Giới hạn lịch sử đưa vào prompt: tối đa N tin nhắn VÀ tối đa M ký tự (lấy tin mới nhất trước)
        max_history=_int('MAX_HISTORY_MESSAGES', 20),
        max_history_chars=_int('MAX_HISTORY_CHARS', 6000),
        cors_origins=[o.strip() for o in origins.split(',') if o.strip()],
        data_dir=data_dir,
        database_url=os.getenv('DATABASE_URL', f'sqlite:///{data_dir.as_posix()}/app.db'),
        openvoice_root=openvoice_root,
        openvoice_ckpt_dir=Path(os.getenv('OPENVOICE_CKPT_DIR', str(openvoice_root / 'checkpoints_v2'))),
        torch_threads=_int('TORCH_NUM_THREADS', 4),
        tts_device=os.getenv('TTS_DEVICE', 'cpu'),
        # Giới hạn độ dài văn bản đọc để một câu trả lời dài không chiếm CPU hàng phút
        tts_max_chars=_int('TTS_MAX_CHARS', 500),
        # tau của OpenVoice: thấp hơn = bám sát âm sắc mẫu hơn, cao hơn = giữ ngữ điệu nền hơn
        openvoice_tau=_float('OPENVOICE_TAU', 0.3),
        voice_max_upload_mb=_int('VOICE_MAX_UPLOAD_MB', 20),
        voice_min_seconds=_float('VOICE_MIN_SECONDS', 3.0),
        voice_max_seconds=_int('VOICE_MAX_SECONDS', 60),
    )
