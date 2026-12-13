from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.models import Character
from app.schemas.chat import ChatRequest, ChatResponse, Usage
from app.schemas.message import MessageRead
from app.services import history, ollama, tts
from app.services.errors import VoiceError
from app.services.persona import build_system_prompt

router = APIRouter(tags=['chat'])


@router.post('/chat', response_model=ChatResponse)
async def post_chat(req: ChatRequest, request: Request, db: Session = Depends(get_db)) -> ChatResponse:
    settings = get_settings()

    character: Character | None = None
    if req.character_id is not None:
        character = await run_in_threadpool(db.get, Character, req.character_id)
        if character is None:
            raise HTTPException(404, f'Không tìm thấy nhân vật id={req.character_id}')
        if character.provider == 'cloud':
            raise HTTPException(501, 'Nhân vật này dùng Cloud API, tính năng chưa được hỗ trợ ở bước hiện tại.')

    model = req.model or (character.model_name if character else None) or settings.default_model
    system_prompt = req.system_prompt or (build_system_prompt(character) if character else None)

    # Lịch sử: có nhân vật -> lấy từ DB; không có -> dùng history client gửi (không lưu)
    if character:
        past = await run_in_threadpool(
            history.recent_for_prompt, db, character.id, settings.max_history, settings.max_history_chars
        )
    else:
        past = [m.model_dump() for m in req.history[-settings.max_history:]]

    messages: list[dict] = []
    if system_prompt:
        messages.append({'role': 'system', 'content': system_prompt})
    messages += past
    messages.append({'role': 'user', 'content': req.message})

    data = await ollama.chat(
        request.app.state.ollama_client,
        settings,
        messages=messages,
        model=model,
        temperature=req.temperature,
        max_tokens=req.max_tokens,
    )
    reply = data['message']['content'].strip()

    # Chỉ lưu SAU KHI Ollama trả lời thành công: lỗi giữa chừng không để lại tin nhắn mồ côi
    user_msg = assistant_msg = None
    tts_error: str | None = None
    if character:
        user_msg, assistant_msg = await run_in_threadpool(
            history.save_exchange, db, character.id, req.message, reply
        )
        # Giọng nói là bước thêm: lỗi ở đây KHÔNG làm mất câu trả lời văn bản đã lưu
        if req.enable_tts:
            try:
                rel = await tts.synthesize_to_media(character, reply, assistant_msg.id, req.speed)
                assistant_msg = await run_in_threadpool(history.set_audio, db, assistant_msg, rel)
            except VoiceError as exc:
                tts_error = exc.detail

    total_ns = data.get('total_duration')
    return ChatResponse(
        reply=reply,
        model=data.get('model', model),
        finish_reason=data.get('done_reason'),
        usage=Usage(
            prompt_tokens=data.get('prompt_eval_count'),
            completion_tokens=data.get('eval_count'),
            duration_ms=int(total_ns / 1_000_000) if total_ns else None,
        ),
        character_id=character.id if character else None,
        user_message=MessageRead.model_validate(user_msg) if user_msg else None,
        assistant_message=MessageRead.model_validate(assistant_msg) if assistant_msg else None,
        tts_error=tts_error,
    )
