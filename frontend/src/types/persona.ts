export type Provider = 'local' | 'cloud';
export type TTSLanguage = 'EN' | 'JP' | 'ZH' | 'KR';
export type Role = 'user' | 'assistant';

export interface Character {
  id: number;
  name: string;
  description: string | null;
  personality: string | null;
  context: string | null;
  background: string | null;
  system_prompt: string | null;
  provider: Provider;
  model_name: string | null;
  tts_language: TTSLanguage;
  speaker_key: string | null;
  has_voice_sample: boolean;
  is_plain_mode: boolean;
  created_at: string;
  updated_at: string;
}

/** Dữ liệu gửi khi tạo / sửa nhân vật (khớp CharacterCreate ở backend). */
export interface CharacterPayload {
  name: string;
  description: string | null;
  personality: string | null;
  context: string | null;
  background: string | null;
  system_prompt: string | null;
  provider: Provider;
  model_name: string | null;
  tts_language: TTSLanguage;
  speaker_key: string | null;
}

export interface ChatMessageItem {
  id: number;
  character_id: number;
  role: Role;
  content: string;
  audio_url: string | null;
  created_at: string;
  /** Chỉ dùng ở client: tin đang gửi, chưa có id thật từ server (id âm). */
  pending?: boolean;
  /** Chỉ dùng ở client: audio vừa tạo, được phép tự phát. */
  fresh?: boolean;
}

export interface ChatUsage {
  prompt_tokens: number | null;
  completion_tokens: number | null;
  duration_ms: number | null;
}

export interface ChatRequestBody {
  message: string;
  character_id: number;
  enable_tts: boolean;
  speed: number;
}

export interface ChatResponse {
  reply: string;
  model: string;
  finish_reason: string | null;
  usage: ChatUsage;
  character_id: number | null;
  user_message: ChatMessageItem | null;
  assistant_message: ChatMessageItem | null;
  tts_error: string | null;
}
