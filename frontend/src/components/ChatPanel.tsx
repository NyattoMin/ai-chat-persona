'use client';

import { Eraser, LoaderCircle, Menu, Pencil, Send, Trash2, Volume2, VolumeX } from 'lucide-react';
import { useEffect, useLayoutEffect, useRef, useState, type KeyboardEvent } from 'react';
import Avatar from '@/components/Avatar';
import Banner from '@/components/Banner';
import ConfirmDialog from '@/components/ConfirmDialog';
import MessageBubble from '@/components/MessageBubble';
import { usePersistedState } from '@/hooks/usePersistedState';
import { useChat } from '@/hooks/useChat';
import { accentFor } from '@/lib/accent';
import { SPEED_OPTIONS } from '@/lib/constants';
import type { Character } from '@/types/persona';

interface ChatPanelProps {
  character: Character;
  onEdit: () => void;
  onDelete: () => void;
  onOpenSidebar: () => void;
}

const iconBtn =
  'rounded-lg p-2 text-slate-500 hover:bg-slate-100 hover:text-slate-900 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-slate-900/40';

/** Dùng với key={character.id}: mỗi nhân vật có state hội thoại riêng. */
export default function ChatPanel({ character, onEdit, onDelete, onOpenSidebar }: ChatPanelProps) {
  const chat = useChat(character.id);
  const accent = accentFor(character.id);

  const [input, setInput] = useState('');
  const [enableTts, setEnableTts] = usePersistedState<boolean>('persona.enableTts', false);
  const [storedSpeed, setSpeed] = usePersistedState<number>('persona.speed', 1);
  const speed = Number.isFinite(storedSpeed) ? Math.min(2, Math.max(0.5, storedSpeed)) : 1;

  const [confirmClear, setConfirmClear] = useState(false);
  const [clearing, setClearing] = useState(false);
  const [clearError, setClearError] = useState<string | null>(null);

  const scrollRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const restoreScroll = useRef<{ height: number; top: number } | null>(null);

  const lastId = chat.messages.at(-1)?.id ?? 0;

  // Cuộn xuống cuối khi có tin mới; giữ nguyên vị trí khi tải thêm tin cũ ở phía trên.
  useLayoutEffect(() => {
    const el = scrollRef.current;
    if (!el) return;
    const saved = restoreScroll.current;
    if (saved) {
      el.scrollTop = el.scrollHeight - saved.height + saved.top;
      restoreScroll.current = null;
    } else {
      el.scrollTop = el.scrollHeight;
    }
  }, [chat.messages.length, lastId, chat.sending]);

  // Ô nhập tự giãn chiều cao theo nội dung (tối đa 160px).
  useEffect(() => {
    const el = inputRef.current;
    if (!el) return;
    el.style.height = 'auto';
    el.style.height = `${Math.min(el.scrollHeight, 160)}px`;
  }, [input]);

  function handleLoadOlder() {
    const el = scrollRef.current;
    if (el) restoreScroll.current = { height: el.scrollHeight, top: el.scrollTop };
    void chat.loadOlder().then((ok) => {
      if (!ok) restoreScroll.current = null;
    });
  }

  async function handleSend() {
    const text = input.trim();
    if (!text || chat.sending) return;
    setInput('');
    const ok = await chat.send(text, { enableTts, speed });
    if (!ok) setInput(text);
  }

  function handleKeyDown(e: KeyboardEvent<HTMLTextAreaElement>) {
    // Không gửi khi đang gõ dấu tiếng Việt / IME (isComposing).
    if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault();
      void handleSend();
    }
  }

  async function handleClear() {
    setClearing(true);
    setClearError(null);
    const err = await chat.clear();
    setClearing(false);
    if (err) setClearError(err);
    else setConfirmClear(false);
  }

  const canSend = input.trim() !== '' && !chat.sending;

  return (
    <div className="flex h-full min-h-0 flex-col bg-white">
      {/* Đầu trang: nhân vật đang trò chuyện */}
      <header className="flex items-center gap-3 border-b border-slate-200 px-4 py-3">
        <button type="button" onClick={onOpenSidebar} aria-label="Mở danh sách nhân vật" className={`${iconBtn} md:hidden`}>
          <Menu className="h-5 w-5" />
        </button>
        <Avatar id={character.id} name={character.name} />
        <div className="min-w-0 flex-1">
          <h2 className="truncate text-sm font-semibold text-slate-900">{character.name}</h2>
          <p className="flex flex-wrap items-center gap-x-2 gap-y-0.5 text-xs text-slate-500">
            <span>{character.is_plain_mode ? 'LLM thuần túy' : 'Nhập vai'}</span>
            {character.has_voice_sample && <span>Có giọng riêng</span>}
            <span className="truncate">{character.model_name ?? 'Model mặc định'}</span>
          </p>
        </div>
        <button type="button" onClick={onEdit} aria-label="Sửa nhân vật" title="Sửa nhân vật" className={iconBtn}>
          <Pencil className="h-4 w-4" />
        </button>
        <button
          type="button"
          onClick={() => {
            setClearError(null);
            setConfirmClear(true);
          }}
          disabled={chat.messages.length === 0}
          aria-label="Xóa lịch sử trò chuyện"
          title="Xóa lịch sử trò chuyện"
          className={`${iconBtn} disabled:opacity-40`}
        >
          <Eraser className="h-4 w-4" />
        </button>
        <button type="button" onClick={onDelete} aria-label="Xóa nhân vật" title="Xóa nhân vật" className={`${iconBtn} hover:text-rose-600`}>
          <Trash2 className="h-4 w-4" />
        </button>
      </header>

      {/* Khung hội thoại */}
      <div ref={scrollRef} className="min-h-0 flex-1 overflow-y-auto">
        <div className="mx-auto w-full max-w-3xl space-y-4 px-4 py-6">
          {chat.hasMore && (
            <div className="flex justify-center">
              <button
                type="button"
                onClick={handleLoadOlder}
                disabled={chat.loadingOlder}
                className="inline-flex items-center gap-2 rounded-lg px-3 py-1.5 text-sm text-slate-600 hover:bg-slate-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-slate-900/40 disabled:opacity-60"
              >
                {chat.loadingOlder && <LoaderCircle className="h-4 w-4 animate-spin motion-reduce:animate-none" aria-hidden="true" />}
                Tải tin nhắn cũ hơn
              </button>
            </div>
          )}

          {chat.loading && (
            <p className="flex items-center justify-center gap-2 py-10 text-sm text-slate-500">
              <LoaderCircle className="h-4 w-4 animate-spin motion-reduce:animate-none" aria-hidden="true" />
              Đang tải lịch sử trò chuyện…
            </p>
          )}

          {!chat.loading && chat.messages.length === 0 && (
            <div className="py-16 text-center">
              <p className="text-base font-medium text-slate-900">Bắt đầu cuộc trò chuyện với {character.name}</p>
              <p className="mx-auto mt-1 max-w-sm text-sm text-slate-500">
                {character.is_plain_mode
                  ? 'Nhân vật này đang ở chế độ LLM thuần túy, sẽ trả lời như một trợ lý thông thường.'
                  : 'Gõ tin nhắn đầu tiên bên dưới. Lịch sử được lưu lại cho lần sau.'}
              </p>
            </div>
          )}

          {chat.messages.map((m) => (
            <MessageBubble
              key={m.id}
              message={m}
              characterId={character.id}
              audioBusy={chat.audioBusyId === m.id}
              audioLocked={chat.audioBusyId !== null}
              onGenerateAudio={(id) => void chat.generateAudio(id, speed)}
            />
          ))}

          {chat.sending && (
            <div className="flex flex-col items-start">
              <div className={`flex items-center gap-1.5 rounded-2xl rounded-bl-md border px-4 py-3 ${accent.bubble}`} role="status" aria-label="Đang soạn câu trả lời">
                {[0, 150, 300].map((delay) => (
                  <span
                    key={delay}
                    style={{ animationDelay: `${delay}ms` }}
                    className={`h-2 w-2 animate-bounce rounded-full motion-reduce:animate-none ${accent.dot}`}
                  />
                ))}
              </div>
              <span className="mt-1 text-xs text-slate-400">Máy chạy bằng CPU nên có thể mất vài chục giây.</span>
            </div>
          )}
        </div>
      </div>

      {/* Thông báo + ô nhập */}
      <div className="border-t border-slate-200 bg-white px-4 pb-4 pt-3">
        <div className="mx-auto w-full max-w-3xl space-y-2">
          {chat.error && (
            <Banner tone="error" onDismiss={chat.dismissError}>
              {chat.error}
            </Banner>
          )}
          {chat.notice && (
            <Banner tone="warning" onDismiss={chat.dismissNotice}>
              {chat.notice}
            </Banner>
          )}

          <div className="rounded-2xl border border-slate-300 bg-white focus-within:border-slate-900 focus-within:ring-2 focus-within:ring-slate-900/10">
            <textarea
              ref={inputRef}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              rows={1}
              maxLength={8000}
              placeholder={`Nhắn cho ${character.name}…`}
              aria-label="Tin nhắn"
              className="block w-full resize-none rounded-2xl bg-transparent px-4 pt-3 text-[15px] leading-6 text-slate-900 placeholder:text-slate-400 focus:outline-none"
            />
            <div className="flex items-center justify-between gap-2 px-2 pb-2 pt-1">
              <div className="flex items-center gap-1">
                <button
                  type="button"
                  onClick={() => setEnableTts(!enableTts)}
                  aria-pressed={enableTts}
                  title="Đọc to câu trả lời của AI (chỉ hỗ trợ EN/JP/ZH/KR)"
                  className={`inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-xs font-medium focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-slate-900/40 ${
                    enableTts ? 'bg-slate-900 text-white' : 'text-slate-600 hover:bg-slate-100'
                  }`}
                >
                  {enableTts ? <Volume2 className="h-4 w-4" aria-hidden="true" /> : <VolumeX className="h-4 w-4" aria-hidden="true" />}
                  Đọc thành tiếng
                </button>
                <select
                  value={speed}
                  onChange={(e) => setSpeed(Number(e.target.value))}
                  aria-label="Tốc độ đọc"
                  className="rounded-lg bg-transparent px-1.5 py-1.5 text-xs text-slate-600 hover:bg-slate-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-slate-900/40"
                >
                  {SPEED_OPTIONS.map((o) => (
                    <option key={o.value} value={o.value}>
                      {o.label}
                    </option>
                  ))}
                </select>
              </div>
              <button
                type="button"
                onClick={() => void handleSend()}
                disabled={!canSend}
                aria-label="Gửi tin nhắn"
                className="inline-flex h-9 w-9 items-center justify-center rounded-xl bg-slate-900 text-white hover:bg-slate-800 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-slate-900/40 disabled:bg-slate-200 disabled:text-slate-400"
              >
                {chat.sending ? (
                  <LoaderCircle className="h-4 w-4 animate-spin motion-reduce:animate-none" aria-hidden="true" />
                ) : (
                  <Send className="h-4 w-4" aria-hidden="true" />
                )}
              </button>
            </div>
          </div>
          <p className="text-xs text-slate-400">Enter để gửi, Shift + Enter để xuống dòng.</p>
        </div>
      </div>

      {confirmClear && (
        <ConfirmDialog
          title="Xóa lịch sử trò chuyện?"
          message={`Toàn bộ tin nhắn và file giọng nói của cuộc trò chuyện với ${character.name} sẽ bị xóa. Nhân vật vẫn được giữ lại.`}
          confirmLabel="Xóa lịch sử"
          busy={clearing}
          error={clearError}
          onConfirm={() => void handleClear()}
          onCancel={() => setConfirmClear(false)}
        />
      )}
    </div>
  );
}
