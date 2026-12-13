import type {
  Character,
  CharacterPayload,
  ChatMessageItem,
  ChatRequestBody,
  ChatResponse,
} from '@/types/persona';

/** Địa chỉ backend, nhúng vào bundle lúc build (NEXT_PUBLIC_API_BASE_URL). */
export const API_BASE = (process.env.NEXT_PUBLIC_API_BASE_URL ?? 'http://localhost:8000').replace(/\/+$/, '');

export class ApiError extends Error {
  readonly status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

/** FastAPI trả `detail` là chuỗi (lỗi nghiệp vụ) hoặc mảng (lỗi kiểm tra dữ liệu 422). */
function detailToMessage(detail: unknown): string | null {
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) {
    const parts = detail
      .map((item: unknown) =>
        typeof item === 'object' && item !== null && 'msg' in item ? String((item as { msg: unknown }).msg) : '',
      )
      .filter((s) => s !== '');
    return parts.length > 0 ? parts.join('; ') : null;
  }
  return null;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, init);
  } catch {
    throw new ApiError(0, `Không kết nối được máy chủ (${API_BASE}). Hãy kiểm tra backend đang chạy.`);
  }

  if (!res.ok) {
    let message = `Lỗi ${res.status}`;
    try {
      const body: unknown = await res.json();
      if (typeof body === 'object' && body !== null && 'detail' in body) {
        message = detailToMessage((body as { detail: unknown }).detail) ?? message;
      }
    } catch {
      // phản hồi lỗi không phải JSON: giữ thông báo mặc định
    }
    throw new ApiError(res.status, message);
  }

  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

function jsonInit(method: string, body: unknown): RequestInit {
  return {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  };
}

export const api = {
  listCharacters: () => request<Character[]>('/characters'),

  createCharacter: (payload: CharacterPayload) => request<Character>('/characters', jsonInit('POST', payload)),

  updateCharacter: (id: number, payload: Partial<CharacterPayload>) =>
    request<Character>(`/characters/${id}`, jsonInit('PATCH', payload)),

  deleteCharacter: (id: number) => request<void>(`/characters/${id}`, { method: 'DELETE' }),

  /** multipart/form-data: không tự đặt Content-Type để trình duyệt thêm boundary. */
  uploadVoice: (id: number, file: File) => {
    const form = new FormData();
    form.append('file', file);
    return request<Character>(`/characters/${id}/voice`, { method: 'POST', body: form });
  },

  deleteVoice: (id: number) => request<Character>(`/characters/${id}/voice`, { method: 'DELETE' }),

  listMessages: (characterId: number, opts: { limit?: number; beforeId?: number } = {}) => {
    const query = new URLSearchParams({ limit: String(opts.limit ?? 50) });
    if (opts.beforeId !== undefined) query.set('before_id', String(opts.beforeId));
    return request<ChatMessageItem[]>(`/characters/${characterId}/messages?${query.toString()}`);
  },

  clearMessages: (characterId: number) => request<void>(`/characters/${characterId}/messages`, { method: 'DELETE' }),

  sendChat: (body: ChatRequestBody) => request<ChatResponse>('/chat', jsonInit('POST', body)),

  generateAudio: (characterId: number, messageId: number, speed: number) =>
    request<ChatMessageItem>(`/characters/${characterId}/messages/${messageId}/audio?speed=${speed}`, {
      method: 'POST',
    }),
};

/** audio_url của backend là đường dẫn tương đối (/media/...): nối với địa chỉ backend. */
export function audioSrc(path: string): string {
  return `${API_BASE}${path}`;
}
