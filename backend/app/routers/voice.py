import shutil
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.models import Character
from app.schemas.character import CharacterRead
from app.services import voice_clone

router = APIRouter(tags=['voice'])

ALLOWED_EXT = {'.wav', '.mp3', '.m4a'}
CHUNK = 1024 * 1024


def _set_voice(db: Session, character: Character, rel_path: str | None) -> Character:
    character.voice_sample_path = rel_path
    db.commit()
    db.refresh(character)
    return character


async def _get_character(db: Session, character_id: int) -> Character:
    character = await run_in_threadpool(db.get, Character, character_id)
    if character is None:
        raise HTTPException(404, f'Không tìm thấy nhân vật id={character_id}')
    return character


@router.post('/characters/{character_id}/voice', response_model=CharacterRead)
async def upload_voice(
    character_id: int,
    file: UploadFile = File(..., description='Giọng mẫu .wav / .mp3 / .m4a, tốt nhất 6–30 giây'),
    db: Session = Depends(get_db),
):
    """Tải giọng mẫu: chuẩn hóa về 22050Hz mono, trích xuất đặc trưng âm sắc (extract_se) và lưu lại."""
    settings = get_settings()
    character = await _get_character(db, character_id)

    ext = Path(file.filename or '').suffix.lower()
    if ext not in ALLOWED_EXT:
        raise HTTPException(422, f'Chỉ hỗ trợ file {", ".join(sorted(ALLOWED_EXT))}')

    tmp_dir = settings.data_dir / 'tmp'
    tmp_dir.mkdir(parents=True, exist_ok=True)
    upload_path = tmp_dir / f'upload_{uuid.uuid4().hex}{ext}'
    limit = settings.voice_max_upload_mb * 1024 * 1024
    size = 0
    try:
        with open(upload_path, 'wb') as out:
            while chunk := await file.read(CHUNK):
                size += len(chunk)
                if size > limit:
                    raise HTTPException(413, f'File quá lớn (tối đa {settings.voice_max_upload_mb}MB)')
                await run_in_threadpool(out.write, chunk)
        rel = await voice_clone.register_voice_sample(character_id, upload_path)
    finally:
        upload_path.unlink(missing_ok=True)

    return await run_in_threadpool(_set_voice, db, character, rel)


@router.delete('/characters/{character_id}/voice', response_model=CharacterRead)
async def delete_voice(character_id: int, db: Session = Depends(get_db)):
    """Xóa giọng mẫu; nhân vật quay về dùng giọng nền của MeloTTS."""
    character = await _get_character(db, character_id)
    voice_dir = get_settings().data_dir / 'voices' / str(character_id)
    await run_in_threadpool(shutil.rmtree, voice_dir, True)
    return await run_in_threadpool(_set_voice, db, character, None)
