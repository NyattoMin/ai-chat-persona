"""Kết nối SQLAlchemy + SQLite."""
from collections.abc import Iterator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings

settings = get_settings()
settings.data_dir.mkdir(parents=True, exist_ok=True)

_is_sqlite = settings.database_url.startswith('sqlite')

engine = create_engine(
    settings.database_url,
    # FastAPI chạy endpoint đồng bộ trong thread pool nên cần tắt kiểm tra cùng thread
    connect_args={'check_same_thread': False} if _is_sqlite else {},
)

if _is_sqlite:

    @event.listens_for(engine, 'connect')
    def _sqlite_pragmas(dbapi_conn, _record):
        cur = dbapi_conn.cursor()
        cur.execute('PRAGMA foreign_keys=ON')  # bắt buộc để ON DELETE CASCADE xóa tin nhắn theo nhân vật
        # Không bật WAL: chế độ này thường lỗi trên bind mount của Docker Desktop (ổ Windows)
        cur.close()


SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db() -> Iterator[Session]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
