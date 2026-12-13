from fastapi import APIRouter, Request

from app.core.config import get_settings
from app.services import ollama
from app.services.voice_engine import get_engine

router = APIRouter(tags=['health'])


@router.get('/health')
def health():
    return {'status': 'ok'}


@router.get('/health/ollama')
async def health_ollama(request: Request):
    settings = get_settings()
    models = await ollama.list_models(request.app.state.ollama_client, settings)
    return {
        'ollama': 'up',
        'base_url': settings.ollama_base_url,
        'default_model': settings.default_model,
        'default_model_available': settings.default_model in models,
        'models': models,
    }


@router.get('/health/voice')
def health_voice():
    """Kiểm tra cấu hình giọng nói mà không nạp model nặng."""
    return get_engine().status()
