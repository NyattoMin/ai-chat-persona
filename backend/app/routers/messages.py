from fastapi import APIRouter, Depends, HTTPException, Query, Response
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import Character, Message
from app.schemas.message import MessageRead
from app.services import history, tts
from app.services.storage import remove_character_audio

router = APIRouter(prefix='/characters/{character_id}/messages', tags=['messages'])


def _ensure_character(db: Session, character_id: int) -> None:
    if db.get(Character, character_id) is None:
        raise HTTPException(404, f'Không tìm thấy nhân vật id={character_id}')


@router.get('', response_model=list[MessageRead])
def list_messages(
    character_id: int,
    limit: int = Query(50, ge=1, le=200, description='Số tin tối đa trả về'),
    before_id: int | None = Query(
        None, ge=1, description='Để trống để lấy tin mới nhất; truyền id tin cũ nhất đang hiển thị để tải thêm tin cũ hơn'
    ),
    db: Session = Depends(get_db),
):
    """Lịch sử hội thoại, thứ tự cũ -> mới. Nếu số tin trả về bằng `limit` thì có thể còn tin cũ hơn."""
    _ensure_character(db, character_id)
    return history.list_messages(db, character_id, limit, before_id)


@router.delete('', status_code=204)
def clear_messages(character_id: int, db: Session = Depends(get_db)):
    """Xóa toàn bộ lịch sử hội thoại (và file audio) của nhân vật; nhân vật vẫn giữ nguyên."""
    _ensure_character(db, character_id)
    history.clear_messages(db, character_id)
    remove_character_audio(character_id)
    return Response(status_code=204)


@router.post('/{message_id}/audio', response_model=MessageRead)
async def generate_audio(
    character_id: int,
    message_id: int,
    speed: float = Query(1.0, ge=0.5, le=2.0, description='Tốc độ đọc'),
    db: Session = Depends(get_db),
):
    """Tạo (hoặc tạo lại) giọng nói cho một tin nhắn của AI.

    Dùng khi muốn hiện văn bản trước rồi mới tạo giọng, hoặc khi lần tạo trong /chat bị lỗi.
    """
    character = await run_in_threadpool(db.get, Character, character_id)
    if character is None:
        raise HTTPException(404, f'Không tìm thấy nhân vật id={character_id}')
    message = await run_in_threadpool(db.get, Message, message_id)
    if message is None or message.character_id != character_id:
        raise HTTPException(404, f'Không tìm thấy tin nhắn id={message_id} của nhân vật này')
    if message.role != 'assistant':
        raise HTTPException(422, 'Chỉ tạo giọng nói cho tin nhắn của AI')

    rel = await tts.synthesize_to_media(character, message.content, message.id, speed)
    return await run_in_threadpool(history.set_audio, db, message, rel)
