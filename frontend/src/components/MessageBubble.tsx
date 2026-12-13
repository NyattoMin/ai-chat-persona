'use client';

import { LoaderCircle, Volume2 } from 'lucide-react';
import type { SyntheticEvent } from 'react';
import { accentFor } from '@/lib/accent';
import { audioSrc } from '@/lib/api';
import { formatTime } from '@/lib/format';
import type { ChatMessageItem } from '@/types/persona';

interface MessageBubbleProps {
  message: ChatMessageItem;
  characterId: number;
  /** Đang tạo giọng cho chính tin này. */
  audioBusy: boolean;
  /** Đang tạo giọng cho một tin khác: khóa nút để không chạy song song. */
  audioLocked: boolean;
  onGenerateAudio: (messageId: number) => void;
}

/** Chỉ cho một đoạn audio phát tại một thời điểm. */
function pauseOthers(e: SyntheticEvent<HTMLAudioElement>) {
  const current = e.currentTarget;
  document.querySelectorAll('audio').forEach((a) => {
    if (a !== current) a.pause();
  });
}

export default function MessageBubble({ message, characterId, audioBusy, audioLocked, onGenerateAudio }: MessageBubbleProps) {
  const isUser = message.role === 'user';
  const accent = accentFor(characterId);

  return (
    <div className={`flex flex-col ${isUser ? 'items-end' : 'items-start'}`}>
      <div
        className={`max-w-[85%] whitespace-pre-wrap break-words rounded-2xl px-4 py-2.5 text-[15px] leading-7 sm:max-w-xl ${
          isUser ? 'rounded-br-md bg-slate-900 text-white' : `rounded-bl-md border text-slate-900 ${accent.bubble}`
        } ${message.pending ? 'opacity-60' : ''}`}
      >
        {message.content}
      </div>

      {!isUser && message.audio_url && (
        <audio
          controls
          preload="none"
          autoPlay={message.fresh}
          src={audioSrc(message.audio_url)}
          onPlay={pauseOthers}
          className="mt-2 h-9 w-full max-w-xs"
        />
      )}

      {!isUser && !message.audio_url && message.id > 0 && (
        <button
          type="button"
          onClick={() => onGenerateAudio(message.id)}
          disabled={audioBusy || audioLocked}
          className="mt-1.5 inline-flex items-center gap-1.5 rounded-md px-2 py-1 text-xs font-medium text-slate-600 hover:bg-slate-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-slate-900/40 disabled:opacity-50"
        >
          {audioBusy ? (
            <LoaderCircle className="h-3.5 w-3.5 animate-spin motion-reduce:animate-none" aria-hidden="true" />
          ) : (
            <Volume2 className="h-3.5 w-3.5" aria-hidden="true" />
          )}
          {audioBusy ? 'Đang tạo giọng nói…' : 'Tạo giọng nói'}
        </button>
      )}

      {!message.pending && <span className="mt-1 text-xs text-slate-400">{formatTime(message.created_at)}</span>}
    </div>
  );
}
