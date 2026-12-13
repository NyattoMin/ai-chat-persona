from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import Character
from app.schemas.character import CharacterCreate, CharacterRead, CharacterUpdate
from app.services.storage import remove_character_files
from app.services.voices import resolve_speaker

router = APIRouter(prefix='/characters', tags=['characters'])


def _get_or_404(db: Session, character_id: int) -> Character:
    character = db.get(Character, character_id)
    if character is None:
        raise HTTPException(404, f'Không tìm thấy nhân vật id={character_id}')
    return character


def _speaker_or_422(language: str, speaker_key: str | None) -> str:
    try:
        return resolve_speaker(language, speaker_key)
    except ValueError as exc:
        raise HTTPException(422, str(exc))


@router.get('', response_model=list[CharacterRead])
def list_characters(db: Session = Depends(get_db)):
    stmt = select(Character).order_by(Character.created_at.desc(), Character.id.desc())
    return db.scalars(stmt).all()


@router.post('', response_model=CharacterRead, status_code=201)
def create_character(payload: CharacterCreate, db: Session = Depends(get_db)):
    data = payload.model_dump()
    data['speaker_key'] = _speaker_or_422(data['tts_language'], data['speaker_key'])
    character = Character(**data)
    db.add(character)
    db.commit()
    db.refresh(character)
    return character


@router.get('/{character_id}', response_model=CharacterRead)
def get_character(character_id: int, db: Session = Depends(get_db)):
    return _get_or_404(db, character_id)


@router.patch('/{character_id}', response_model=CharacterRead)
def update_character(character_id: int, payload: CharacterUpdate, db: Session = Depends(get_db)):
    character = _get_or_404(db, character_id)
    changes = payload.model_dump(exclude_unset=True)

    if 'speaker_key' in changes or 'tts_language' in changes:
        language = changes.get('tts_language', character.tts_language)
        if 'speaker_key' in changes:
            requested = changes['speaker_key']
        elif language == character.tts_language:
            requested = character.speaker_key      # ngôn ngữ không đổi: giữ giọng cũ
        else:
            requested = None                       # đổi ngôn ngữ: về giọng mặc định
        changes['speaker_key'] = _speaker_or_422(language, requested)

    if changes:
        for key, value in changes.items():
            setattr(character, key, value)
        db.commit()
        db.refresh(character)
    return character


@router.delete('/{character_id}', status_code=204)
def delete_character(character_id: int, db: Session = Depends(get_db)):
    character = _get_or_404(db, character_id)
    db.delete(character)  # lịch sử tin nhắn bị xóa theo (cascade)
    db.commit()
    remove_character_files(character_id)
    return Response(status_code=204)
