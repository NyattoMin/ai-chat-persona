from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Index, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.character import Character


class Message(Base):
    __tablename__ = 'messages'
    # Truy vấn chính: "N tin gần nhất của nhân vật X" -> lọc character_id, sắp xếp theo id
    __table_args__ = (Index('ix_messages_character_id_id', 'character_id', 'id'),)

    id: Mapped[int] = mapped_column(primary_key=True)
    character_id: Mapped[int] = mapped_column(ForeignKey('characters.id', ondelete='CASCADE'))
    role: Mapped[str] = mapped_column(String(20))  # 'user' | 'assistant'
    content: Mapped[str] = mapped_column(Text)
    # Dành cho bước TTS: đường dẫn tương đối (so với data_dir/audio) của file giọng nói
    audio_path: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    character: Mapped['Character'] = relationship(back_populates='messages')

    @property
    def audio_url(self) -> str | None:
        # Sẽ được phục vụ bằng static mount /media ở bước TTS
        return f'/media/{self.audio_path}' if self.audio_path else None
