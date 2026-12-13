"""Import mọi model ở đây để đăng ký bảng vào Base.metadata (create_all cần thấy chúng)."""
from app.models.character import Character
from app.models.message import Message

__all__ = ['Character', 'Message']
