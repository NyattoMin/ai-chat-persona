"""Client gọi Ollama qua REST (/api/chat, /api/tags)."""
import httpx

from app.core.config import Settings


class OllamaError(Exception):
    def __init__(self, status_code: int, detail: str):
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


async def _request(client: httpx.AsyncClient, settings: Settings, method: str, path: str, **kwargs) -> httpx.Response:
    try:
        return await client.request(method, path, **kwargs)
    except (httpx.ConnectError, httpx.ConnectTimeout):
        raise OllamaError(
            503,
            f'Không kết nối được Ollama tại {settings.ollama_base_url}. '
            'Hãy kiểm tra Ollama đang chạy trên máy host (nếu lỗi connection refused, đặt OLLAMA_HOST=0.0.0.0).',
        )
    except httpx.TimeoutException:
        raise OllamaError(504, f'Ollama không phản hồi trong {int(settings.request_timeout)} giây.')
    except httpx.HTTPError as exc:
        raise OllamaError(502, f'Lỗi khi gọi Ollama: {exc.__class__.__name__}')


async def chat(
    client: httpx.AsyncClient,
    settings: Settings,
    *,
    messages: list[dict],
    model: str,
    temperature: float,
    max_tokens: int | None,
) -> dict:
    options: dict = {
        'temperature': temperature,
        'num_thread': settings.num_thread,
        'num_ctx': settings.num_ctx,
    }
    if max_tokens:
        options['num_predict'] = max_tokens

    payload = {
        'model': model,
        'messages': messages,
        'stream': False,
        'options': options,
        'keep_alive': '10m',  # giữ model trong RAM, tránh nạp lại mỗi tin nhắn
    }
    resp = await _request(client, settings, 'POST', '/api/chat', json=payload)

    if resp.status_code == 404:
        raise OllamaError(404, f"Model '{model}' chưa có trong Ollama. Chạy: ollama pull {model}")
    if resp.status_code >= 400:
        raise OllamaError(502, f'Ollama trả lỗi {resp.status_code}: {resp.text[:300]}')

    data = resp.json()
    content = (data.get('message') or {}).get('content', '')
    if not content.strip():
        raise OllamaError(502, 'Ollama trả về nội dung rỗng.')
    return data


async def list_models(client: httpx.AsyncClient, settings: Settings) -> list[str]:
    resp = await _request(client, settings, 'GET', '/api/tags')
    if resp.status_code >= 400:
        raise OllamaError(502, f'Ollama trả lỗi {resp.status_code}')
    return [m.get('name', '') for m in resp.json().get('models', [])]
