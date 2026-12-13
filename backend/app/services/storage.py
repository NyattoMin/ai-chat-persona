"""Dọn file gắn với nhân vật (giọng mẫu, audio đầu ra)."""
import shutil

from app.core.config import get_settings


def remove_character_files(character_id: int) -> None:
    # Đường dẫn dựng từ id số nguyên (không đọc từ DB) nên không thể bị trỏ ra ngoài data_dir
    base = get_settings().data_dir
    for sub in ('voices', 'audio'):
        shutil.rmtree(base / sub / str(character_id), ignore_errors=True)


def remove_character_audio(character_id: int) -> None:
    shutil.rmtree(get_settings().data_dir / 'audio' / str(character_id), ignore_errors=True)


def remove_audio_file(rel_path: str | None) -> None:
    """Xóa một file audio theo đường dẫn tương đối; từ chối mọi đường dẫn thoát ra ngoài data/audio."""
    if not rel_path:
        return
    base = (get_settings().data_dir / 'audio').resolve()
    target = (base / rel_path).resolve()
    if base in target.parents:
        target.unlink(missing_ok=True)


def remove_orphan_files(existing_ids: set[int]) -> int:
    """Xóa thư mục audio/voices của nhân vật không còn trong DB (sau sự cố hoặc xóa tay DB).

    Chỉ đụng tới thư mục con có tên là số nguyên. Trả về số thư mục đã xóa.
    """
    base = get_settings().data_dir
    removed = 0
    for sub in ('audio', 'voices'):
        root = base / sub
        if not root.is_dir():
            continue
        for child in root.iterdir():
            if child.is_dir() and child.name.isdigit() and int(child.name) not in existing_ids:
                shutil.rmtree(child, ignore_errors=True)
                removed += 1
    return removed
