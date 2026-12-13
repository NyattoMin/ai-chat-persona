"""Dựng system prompt từ nhân vật."""
from app.models import Character


def build_system_prompt(c: Character) -> str | None:
    custom = (c.system_prompt or '').strip()

    # Chế độ LLM thuần túy: bỏ qua tên/mô tả/tính cách/bối cảnh,
    # chỉ giữ chỉ dẫn system_prompt nếu người dùng có điền.
    if c.is_plain_mode:
        return custom or None

    parts = [f'Bạn đang nhập vai nhân vật tên "{c.name}".']
    if c.description:
        parts.append(f'Mô tả: {c.description}')
    if c.personality:
        parts.append(f'Tính cách: {c.personality}')
    if c.context:
        parts.append(f'Bối cảnh: {c.context}')
    if c.background:
        parts.append(f'Kiến thức nền: {c.background}')
    if custom:
        parts.append(f'Chỉ dẫn: {custom}')
    parts.append('Trả lời bằng ngôn ngữ người dùng đang dùng, giữ đúng vai và giọng điệu của nhân vật.')
    return '\n'.join(parts)
