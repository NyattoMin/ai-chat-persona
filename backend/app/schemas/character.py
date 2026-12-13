from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.common import UTCDatetime

Provider = Literal['local', 'cloud']
TTSLanguage = Literal['EN', 'JP', 'ZH', 'KR']

_OPTIONAL_TEXT = (
    'description', 'personality', 'context', 'background',
    'system_prompt', 'model_name', 'speaker_key',
)


def _blank_to_none(v: str | None) -> str | None:
    """Chuỗi rỗng / toàn khoảng trắng coi như null."""
    if v is None:
        return None
    return v.strip() or None


def _clean_name(v: str) -> str:
    v = v.strip()
    if not v:
        raise ValueError('name không được để trống')
    return v


class CharacterCreate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            'examples': [
                {
                    'name': 'Linh',
                    'description': 'Cô bạn thân hay đùa',
                    'personality': 'Vui vẻ, hay trêu chọc, quan tâm người khác',
                    'context': 'Đang trò chuyện với bạn thân sau giờ học',
                    'background': 'Sinh viên năm 3, thích nhiếp ảnh',
                    'system_prompt': 'Nói chuyện tự nhiên, câu ngắn gọn.',
                    'provider': 'local',
                    'tts_language': 'EN',
                }
            ]
        }
    )

    name: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    personality: str | None = Field(default=None, max_length=4000)
    context: str | None = Field(default=None, max_length=4000)
    background: str | None = Field(default=None, max_length=8000)
    system_prompt: str | None = Field(default=None, max_length=8000)
    provider: Provider = 'local'
    model_name: str | None = Field(default=None, max_length=200)
    tts_language: TTSLanguage = 'EN'
    # None = tự chọn giọng mặc định theo ngôn ngữ (EN -> EN-Default, JP -> JP, ...)
    speaker_key: str | None = Field(default=None, max_length=50)

    @field_validator('name')
    @classmethod
    def _name(cls, v: str) -> str:
        return _clean_name(v)

    @field_validator(*_OPTIONAL_TEXT)
    @classmethod
    def _blank(cls, v: str | None) -> str | None:
        return _blank_to_none(v)


class CharacterUpdate(BaseModel):
    """PATCH: chỉ trường nào có trong body mới bị đổi.

    Đặt personality = null và context = null để chuyển nhân vật sang chế độ LLM thuần túy.
    """

    model_config = ConfigDict(
        json_schema_extra={'examples': [{'description': 'Mô tả mới của nhân vật'}]}
    )

    # Các trường không cho phép null: khai báo kiểu không-Optional nhưng mặc định None.
    # Pydantic không kiểm tra giá trị mặc định, và body gửi null tường minh sẽ bị từ chối.
    name: str = Field(default=None, min_length=1, max_length=100)
    provider: Provider = Field(default=None)
    tts_language: TTSLanguage = Field(default=None)

    description: str | None = Field(default=None, max_length=500)
    personality: str | None = Field(default=None, max_length=4000)
    context: str | None = Field(default=None, max_length=4000)
    background: str | None = Field(default=None, max_length=8000)
    system_prompt: str | None = Field(default=None, max_length=8000)
    model_name: str | None = Field(default=None, max_length=200)
    speaker_key: str | None = Field(default=None, max_length=50)

    @field_validator('name')
    @classmethod
    def _name(cls, v: str) -> str:
        return _clean_name(v)

    @field_validator(*_OPTIONAL_TEXT)
    @classmethod
    def _blank(cls, v: str | None) -> str | None:
        return _blank_to_none(v)


class CharacterRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None
    personality: str | None
    context: str | None
    background: str | None
    system_prompt: str | None
    provider: Provider
    model_name: str | None
    tts_language: TTSLanguage
    speaker_key: str | None
    has_voice_sample: bool
    is_plain_mode: bool
    created_at: UTCDatetime
    updated_at: UTCDatetime
