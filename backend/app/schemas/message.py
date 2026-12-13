from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.schemas.common import UTCDatetime

Role = Literal['user', 'assistant']


class MessageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    character_id: int
    role: Role
    content: str
    audio_url: str | None
    created_at: UTCDatetime
