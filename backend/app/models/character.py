from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.message import Message


class Character(Base):
    __tablename__ = 'characters'

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    description: Mapped[str | None] = mapped_column(Text)
    personality: Mapped[str | None] = mapped_column(Text)
    context: Mapped[str | None] = mapped_column(Text)
    background: Mapped[str | None] = mapped_column(Text)
    system_prompt: Mapped[str | None] = mapped_column(Text)

    provider: Mapped[str] = mapped_column(String(20), default='local', server_default='local')
    model_name: Mapped[str | None] = mapped_column(String(200))

    tts_language: Mapped[str] = mapped_column(String(5), default='EN', server_default='EN')
    speaker_key: Mapped[str | None] = mapped_column(String(50))
    voice_sample_path: Mapped[str | None] = mapped_column(String(500))

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    # Xóa nhân vật thì xóa luôn lịch sử (cascade ở cả ORM lẫn khóa ngoại của SQLite)
    messages: Mapped[list['Message']] = relationship(
        back_populates='character',
        cascade='all, delete-orphan',
        passive_deletes=True,
    )

    @property
    def has_voice_sample(self) -> bool:
        return bool(self.voice_sample_path)

    @property
    def is_plain_mode(self) -> bool:
        """Chế độ LLM thuần túy khi cả personality và context đều trống."""
        return not (self.personality or self.context)
