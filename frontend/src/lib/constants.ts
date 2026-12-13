import type { TTSLanguage } from '@/types/persona';

/** Phải khớp VOICE_MAX_UPLOAD_MB ở backend (mặc định 20). */
export const MAX_VOICE_MB = 20;
export const ALLOWED_VOICE_EXT: readonly string[] = ['.wav', '.mp3', '.m4a'];
export const MESSAGE_PAGE_SIZE = 50;

export const LANGUAGE_LABELS: Record<TTSLanguage, string> = {
  EN: 'Tiếng Anh',
  JP: 'Tiếng Nhật',
  ZH: 'Tiếng Trung',
  KR: 'Tiếng Hàn',
};

export const SPEAKERS: Record<TTSLanguage, readonly string[]> = {
  EN: ['EN-Default', 'EN-US', 'EN-BR', 'EN_INDIA', 'EN-AU'],
  JP: ['JP'],
  ZH: ['ZH'],
  KR: ['KR'],
};

export const DEFAULT_SPEAKER: Record<TTSLanguage, string> = {
  EN: 'EN-Default',
  JP: 'JP',
  ZH: 'ZH',
  KR: 'KR',
};

export const SPEED_OPTIONS: ReadonlyArray<{ value: number; label: string }> = [
  { value: 0.8, label: 'Chậm' },
  { value: 1, label: 'Vừa' },
  { value: 1.2, label: 'Nhanh' },
];
