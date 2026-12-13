"""Làm sạch văn bản trước khi đưa vào TTS."""
import re
import unicodedata

from app.services.errors import VoiceError

_CODE_BLOCK = re.compile(r'```.*?```', re.S)
_BOLD = re.compile(r'\*\*([^*\n]+)\*\*')
_ACTION = re.compile(r'\*[^*\n]{1,80}\*')            # *cười*, *thở dài* ... (hành động nhập vai)
_URL = re.compile(r'https?://\S+')
_MARKDOWN = re.compile(r'[*_`#>~|]+')
_EMOJI = re.compile('[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D]+')
_SPACES = re.compile(r'\s+')
_SENTENCE_END = '.!?。！？…\n'

# Toàn bộ chữ cái có dấu của tiếng Việt
_VI_CHARS = set(
    'àáảãạăằắẳẵặâầấẩẫậđèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵ'
)


def clean_for_tts(text: str) -> str:
    t = unicodedata.normalize('NFC', text)
    t = _CODE_BLOCK.sub(' ', t)
    t = _BOLD.sub(r'\1', t)      # **đậm** -> giữ nội dung
    t = _ACTION.sub(' ', t)      # *hành động* -> bỏ hẳn
    t = _URL.sub(' ', t)
    t = _MARKDOWN.sub(' ', t)
    t = _EMOJI.sub(' ', t)
    return _SPACES.sub(' ', t).strip()


def truncate_sentences(text: str, max_chars: int) -> str:
    """Cắt về tối đa max_chars, ưu tiên cắt ở cuối câu."""
    if len(text) <= max_chars:
        return text
    cut = text[:max_chars]
    idx = max(cut.rfind(c) for c in _SENTENCE_END)
    if idx >= max_chars * 0.3:
        cut = cut[: idx + 1]
    return cut.strip()


def prepare_text(text: str, max_chars: int) -> str:
    cleaned = clean_for_tts(text)
    if not cleaned:
        raise VoiceError(422, 'Không có nội dung để đọc (văn bản rỗng sau khi loại bỏ ký hiệu/emoji).')
    return truncate_sentences(cleaned, max_chars)


def looks_vietnamese(text: str) -> bool:
    """Nhận diện tiếng Việt bằng tỷ lệ chữ có dấu đặc trưng (EN/JP/ZH/KR không có các chữ này)."""
    letters = [c for c in text.lower() if c.isalpha()]
    if not letters:
        return False
    viet = sum(1 for c in letters if c in _VI_CHARS)
    return viet >= 2 and viet / len(letters) >= 0.04
