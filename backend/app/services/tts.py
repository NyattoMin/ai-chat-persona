"""Tạo giọng nói cho một đoạn văn của nhân vật (có hoặc không nhân bản giọng)."""
import time

from app.core.config import get_settings
from app.models import Character
from app.services.errors import VoiceError
from app.services.text_utils import looks_vietnamese, prepare_text
from app.services.voice_engine import get_engine
from app.services.voices import resolve_speaker


async def synthesize_to_media(character: Character, text: str, message_id: int, speed: float) -> str:
    """Tạo file WAV trong data/audio/{character_id}/. Trả về đường dẫn tương đối (so với data/audio)."""
    settings = get_settings()
    engine = get_engine()

    clean = prepare_text(text, settings.tts_max_chars)
    if looks_vietnamese(clean):
        raise VoiceError(
            422,
            'MeloTTS chưa hỗ trợ tiếng Việt (chỉ EN/JP/ZH/KR). '
            'Hãy cho nhân vật trả lời bằng ngôn ngữ của giọng đọc, ví dụ thêm vào system_prompt: '
            '"Always reply in English."',
        )

    language = character.tts_language
    try:
        speaker_key = resolve_speaker(language, character.speaker_key)
    except ValueError as exc:
        raise VoiceError(422, str(exc))

    # Có giọng mẫu -> nhân bản; không có -> giọng nền của MeloTTS
    voice_dir = settings.data_dir / 'voices' / str(character.id)
    se_path = voice_dir / 'se.pth'
    target_se = None
    if character.voice_sample_path:
        if not se_path.exists():
            reference = voice_dir / 'reference.wav'
            if reference.exists():           # đặc trưng giọng bị mất: tạo lại từ file mẫu
                await engine.run(engine.extract_se, reference, se_path)
        if se_path.exists():
            target_se = se_path

    rel = f'{character.id}/{message_id}_{int(time.time())}.wav'
    await engine.run(
        engine.synthesize,
        text=clean,
        language=language,
        speaker_key=speaker_key,
        speed=speed,
        target_se_path=target_se,
        out_path=settings.data_dir / 'audio' / rel,
    )
    return rel
