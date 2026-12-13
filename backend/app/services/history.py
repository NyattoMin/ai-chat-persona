"""Lưu và truy vấn lịch sử hội thoại (hàm đồng bộ; endpoint async gọi qua run_in_threadpool)."""
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models import Message
from app.services.storage import remove_audio_file


def recent_for_prompt(db: Session, character_id: int, max_messages: int, max_chars: int) -> list[dict]:
    """Lấy các tin gần nhất để đưa vào prompt, theo thứ tự cũ -> mới.

    Giới hạn kép: tối đa `max_messages` tin và tổng độ dài tối đa `max_chars` ký tự
    (tin mới nhất luôn được giữ), để không tràn ngữ cảnh của model chạy trên CPU.
    """
    stmt = (
        select(Message.role, Message.content)
        .where(Message.character_id == character_id)
        .order_by(Message.id.desc())
        .limit(max_messages)
    )
    kept: list[dict] = []
    total = 0
    for role, content in db.execute(stmt):  # mới nhất trước
        total += len(content)
        if kept and total > max_chars:
            break
        kept.append({'role': role, 'content': content})
    kept.reverse()
    return kept


def save_exchange(db: Session, character_id: int, user_text: str, assistant_text: str) -> tuple[Message, Message]:
    """Lưu cặp (tin người dùng, tin AI) trong một giao dịch duy nhất."""
    user_msg = Message(character_id=character_id, role='user', content=user_text)
    assistant_msg = Message(character_id=character_id, role='assistant', content=assistant_text)
    db.add_all([user_msg, assistant_msg])
    db.commit()
    # created_at do SQLite điền (server_default) nên phải refresh mới đọc được
    db.refresh(user_msg)
    db.refresh(assistant_msg)
    return user_msg, assistant_msg


def list_messages(db: Session, character_id: int, limit: int, before_id: int | None) -> list[Message]:
    """Trang tin nhắn, thứ tự cũ -> mới. `before_id` dùng để tải thêm tin cũ hơn."""
    stmt = select(Message).where(Message.character_id == character_id)
    if before_id is not None:
        stmt = stmt.where(Message.id < before_id)
    stmt = stmt.order_by(Message.id.desc()).limit(limit)
    rows = list(db.scalars(stmt))
    rows.reverse()
    return rows


def clear_messages(db: Session, character_id: int) -> int:
    result = db.execute(delete(Message).where(Message.character_id == character_id))
    db.commit()
    return result.rowcount


def set_audio(db: Session, message: Message, rel_path: str) -> Message:
    """Gắn file audio mới cho tin nhắn và xóa file audio cũ (nếu có)."""
    old = message.audio_path
    message.audio_path = rel_path
    db.commit()
    db.refresh(message)
    if old and old != rel_path:
        remove_audio_file(old)
    return message
