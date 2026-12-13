import logging
import re
import shutil
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select
from starlette.middleware.base import BaseHTTPMiddleware

from app import models  # noqa: F401  (import để đăng ký bảng vào Base.metadata)
from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.models import Character
from app.routers import characters, chat, health, messages, voice
from app.services.errors import VoiceError
from app.services.ollama import OllamaError
from app.services.storage import remove_orphan_files
from app.services.voice_engine import get_engine

log = logging.getLogger('app')

_settings = get_settings()
for _sub in ('audio', 'voices'):
    (_settings.data_dir / _sub).mkdir(parents=True, exist_ok=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    # Dọn file tạm còn sót từ lần chạy trước (upload dang dở)
    tmp = settings.data_dir / 'tmp'
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True, exist_ok=True)
    # Tạo bảng nếu chưa có (bảng mới như messages được thêm tự động).
    # Đổi cấu trúc BẢNG ĐÃ CÓ sau này cần migration (Alembic) hoặc xóa app.db.
    Base.metadata.create_all(bind=engine)
    # Xóa audio/giọng mẫu của nhân vật không còn tồn tại (phòng khi lần xóa trước bị gián đoạn)
    with SessionLocal() as db:
        existing_ids = set(db.scalars(select(Character.id)))
    removed = remove_orphan_files(existing_ids)
    if removed:
        log.info('Đã dọn %d thư mục file mồ côi', removed)
    # Một client dùng chung cho toàn bộ request (tái sử dụng kết nối)
    app.state.ollama_client = httpx.AsyncClient(
        base_url=settings.ollama_base_url,
        timeout=httpx.Timeout(settings.request_timeout, connect=5.0),
    )
    yield
    await app.state.ollama_client.aclose()
    get_engine().shutdown()


app = FastAPI(title='AI Chat Persona', lifespan=lifespan)


# --- Giới hạn dung lượng upload giọng mẫu -------------------------------------------------
# Starlette nhận trọn file multipart (ghi tạm ra đĩa) TRƯỚC khi gọi endpoint, nên kiểm tra trong
# endpoint là quá muộn. Middleware này từ chối sớm dựa trên Content-Length. Trường hợp client không
# gửi Content-Length (chunked), endpoint vẫn kiểm tra lại khi đọc từng khối.
_VOICE_UPLOAD_PATH = re.compile(r'^/characters/\d+/voice/?$')


async def limit_voice_upload(request: Request, call_next):
    if request.method == 'POST' and _VOICE_UPLOAD_PATH.match(request.url.path):
        length = request.headers.get('content-length', '')
        limit = (_settings.voice_max_upload_mb + 1) * 1024 * 1024  # +1MB cho phần đầu multipart
        if length.isdigit() and int(length) > limit:
            return JSONResponse(
                status_code=413,
                content={'detail': f'File quá lớn (tối đa {_settings.voice_max_upload_mb}MB).'},
            )
    return await call_next(request)


# Middleware thêm sau nằm NGOÀI: CORS phải ở ngoài cùng để cả phản hồi 413 cũng có header CORS,
# nếu không trình duyệt sẽ báo "Failed to fetch" thay vì hiện thông báo lỗi.
app.add_middleware(BaseHTTPMiddleware, dispatch=limit_voice_upload)
app.add_middleware(
    CORSMiddleware,
    allow_origins=_settings.cors_origins,
    allow_methods=['*'],
    allow_headers=['*'],
)


@app.exception_handler(OllamaError)
async def ollama_error_handler(_: Request, exc: OllamaError):
    return JSONResponse(status_code=exc.status_code, content={'detail': exc.detail})


@app.exception_handler(VoiceError)
async def voice_error_handler(_: Request, exc: VoiceError):
    return JSONResponse(status_code=exc.status_code, content={'detail': exc.detail})


class AudioFiles(StaticFiles):
    """Phục vụ audio đầu ra. Tên file có id + mốc thời gian nên không bao giờ bị ghi đè -> cache lâu được."""

    async def get_response(self, path: str, scope):
        response = await super().get_response(path, scope)
        if response.status_code == 200:
            response.headers['Cache-Control'] = 'public, max-age=31536000, immutable'
        return response


# Chỉ phục vụ audio đầu ra. KHÔNG mở thư mục voices (giọng mẫu của người dùng).
app.mount('/media', AudioFiles(directory=_settings.data_dir / 'audio'), name='media')

app.include_router(health.router)
app.include_router(characters.router)
app.include_router(messages.router)
app.include_router(voice.router)
app.include_router(chat.router)
