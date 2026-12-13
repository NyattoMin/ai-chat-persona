"""Quy tắc chọn giọng nền (speaker_key) theo ngôn ngữ MeloTTS."""

DEFAULT_SPEAKER = {
    'EN': 'EN-Default',
    'JP': 'JP',
    'ZH': 'ZH',
    'KR': 'KR',
}


def resolve_speaker(language: str, speaker_key: str | None) -> str:
    """Trả về speaker_key hợp lệ cho ngôn ngữ; ném ValueError nếu không khớp."""
    if not speaker_key:
        return DEFAULT_SPEAKER[language]
    # Các key của MeloTTS đều bắt đầu bằng mã ngôn ngữ: EN-US, EN-Default, EN_INDIA, JP, ZH, KR
    if not speaker_key.upper().startswith(language):
        raise ValueError(f"speaker_key '{speaker_key}' không khớp ngôn ngữ {language}")
    return speaker_key
