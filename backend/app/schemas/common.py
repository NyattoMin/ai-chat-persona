from datetime import datetime, timezone
from typing import Annotated

from pydantic import AfterValidator


def _as_utc(v: datetime) -> datetime:
    # SQLite lưu giờ UTC nhưng trả về datetime "naive". Gắn múi giờ UTC để JSON có hậu tố Z,
    # nếu không trình duyệt (VN, UTC+7) sẽ hiểu nhầm là giờ địa phương và lệch 7 tiếng.
    return v.replace(tzinfo=timezone.utc) if v.tzinfo is None else v.astimezone(timezone.utc)


UTCDatetime = Annotated[datetime, AfterValidator(_as_utc)]
