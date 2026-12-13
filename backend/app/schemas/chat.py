from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.message import MessageRead, Role


def _blank_to_none(v: str | None) -> str | None:
    if v is None:
        return None
    return v.strip() or None


class ChatMessage(BaseModel):
    role: Role
    content: str = Field(min_length=1, max_length=8000)


class ChatRequest(BaseModel):
    # Ví dụ mặc định hiển thị trong Swagger. Nếu thiếu, Swagger tự điền giá trị tối thiểu
    # (vd. max_tokens = 1) khiến AI chỉ trả lời đúng 1 token.
    model_config = ConfigDict(
        json_schema_extra={'examples': [{'message': 'Xin chào, bạn là ai?', 'character_id': 1}]}
    )

    message: str = Field(min_length=1, max_length=8000)
    # Có character_id: lịch sử lấy từ DB và cuộc trò chuyện được LƯU lại.
    # Không có: LLM thuần túy, không lưu gì.
    character_id: int | None = Field(default=None, ge=1)
    # Chỉ dùng khi KHÔNG có character_id (chế độ không lưu); bị bỏ qua nếu có character_id.
    history: list[ChatMessage] = Field(default_factory=list, max_length=100)
    # Nếu có sẽ ghi đè system prompt sinh từ nhân vật
    system_prompt: str | None = Field(default=None, max_length=8000)
    model: str | None = Field(default=None, max_length=200)
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int | None = Field(default=None, ge=1, le=4096)
    # Đọc thành tiếng câu trả lời (cần character_id vì giọng đọc cấu hình theo nhân vật)
    enable_tts: bool = False
    speed: float = Field(default=1.0, ge=0.5, le=2.0)

    @model_validator(mode='after')
    def _tts_needs_character(self):
        if self.enable_tts and self.character_id is None:
            raise ValueError('enable_tts yêu cầu character_id (giọng đọc được cấu hình theo nhân vật)')
        return self

    @field_validator('message')
    @classmethod
    def _not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError('message không được để trống')
        return v

    @field_validator('system_prompt', 'model')
    @classmethod
    def _blank(cls, v: str | None) -> str | None:
        return _blank_to_none(v)


class Usage(BaseModel):
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    duration_ms: int | None = None


class ChatResponse(BaseModel):
    reply: str
    model: str
    # 'stop' = AI tự kết thúc; 'length' = bị cắt vì chạm giới hạn max_tokens / ngữ cảnh
    finish_reason: str | None = None
    usage: Usage
    # Chỉ có khi chat với nhân vật (đã lưu vào DB): giao diện dùng id/created_at để hiển thị
    character_id: int | None = None
    user_message: MessageRead | None = None
    assistant_message: MessageRead | None = None
    # Nếu tạo giọng nói thất bại, văn bản vẫn được trả về và lý do nằm ở đây
    tts_error: str | None = None
