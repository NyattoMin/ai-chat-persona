'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import { api } from '@/lib/api';
import { MESSAGE_PAGE_SIZE } from '@/lib/constants';
import { errorMessage } from '@/lib/format';
import type { ChatMessageItem } from '@/types/persona';

export interface SendOptions {
  enableTts: boolean;
  speed: number;
}

/**
 * Trạng thái hội thoại của MỘT nhân vật. Component dùng hook này phải được `key={character.id}`
 * để chuyển nhân vật = tạo lại state từ đầu.
 */
export function useChat(characterId: number) {
  const [messages, setMessages] = useState<ChatMessageItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadingOlder, setLoadingOlder] = useState(false);
  const [hasMore, setHasMore] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [audioBusyId, setAudioBusyId] = useState<number | null>(null);
  const nextTempId = useRef(-1);

  // Tải trang tin nhắn mới nhất
  useEffect(() => {
    let cancelled = false;
    api
      .listMessages(characterId, { limit: MESSAGE_PAGE_SIZE })
      .then((items) => {
        if (cancelled) return;
        setMessages(items);
        setHasMore(items.length === MESSAGE_PAGE_SIZE);
      })
      .catch((e: unknown) => {
        if (!cancelled) setError(errorMessage(e));
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [characterId]);

  /** Tải thêm tin cũ hơn. Trả về true nếu thành công. */
  const loadOlder = useCallback(async (): Promise<boolean> => {
    const oldest = messages.find((m) => m.id > 0);
    if (!oldest || loadingOlder) return false;
    setLoadingOlder(true);
    try {
      const older = await api.listMessages(characterId, { limit: MESSAGE_PAGE_SIZE, beforeId: oldest.id });
      setMessages((prev) => [...older, ...prev]);
      setHasMore(older.length === MESSAGE_PAGE_SIZE);
      return true;
    } catch (e) {
      setError(errorMessage(e));
      return false;
    } finally {
      setLoadingOlder(false);
    }
  }, [characterId, messages, loadingOlder]);

  /** Gửi tin nhắn. Trả về false nếu lỗi để giao diện khôi phục nội dung đã gõ. */
  const send = useCallback(
    async (text: string, opts: SendOptions): Promise<boolean> => {
      const tempId = nextTempId.current;
      nextTempId.current -= 1;
      const optimistic: ChatMessageItem = {
        id: tempId,
        character_id: characterId,
        role: 'user',
        content: text,
        audio_url: null,
        created_at: new Date().toISOString(),
        pending: true,
      };
      setMessages((prev) => [...prev, optimistic]);
      setSending(true);
      setError(null);
      setNotice(null);

      try {
        const res = await api.sendChat({
          message: text,
          character_id: characterId,
          enable_tts: opts.enableTts,
          speed: opts.speed,
        });
        setMessages((prev) => {
          const rest = prev.filter((m) => m.id !== tempId);
          const added: ChatMessageItem[] = [];
          if (res.user_message) added.push(res.user_message);
          if (res.assistant_message) {
            added.push({ ...res.assistant_message, fresh: res.assistant_message.audio_url !== null });
          }
          return [...rest, ...added];
        });
        if (res.tts_error) setNotice(`Chưa tạo được giọng nói: ${res.tts_error}`);
        return true;
      } catch (e) {
        setMessages((prev) => prev.filter((m) => m.id !== tempId));
        setError(errorMessage(e));
        return false;
      } finally {
        setSending(false);
      }
    },
    [characterId],
  );

  /** Tạo (hoặc tạo lại) giọng nói cho một tin của AI. */
  const generateAudio = useCallback(
    async (messageId: number, speed: number): Promise<void> => {
      setAudioBusyId(messageId);
      setNotice(null);
      try {
        const updated = await api.generateAudio(characterId, messageId, speed);
        setMessages((prev) => prev.map((m) => (m.id === updated.id ? { ...updated, fresh: true } : m)));
      } catch (e) {
        setNotice(`Chưa tạo được giọng nói: ${errorMessage(e)}`);
      } finally {
        setAudioBusyId(null);
      }
    },
    [characterId],
  );

  /** Xóa toàn bộ lịch sử. Trả về thông báo lỗi, hoặc null nếu thành công. */
  const clear = useCallback(async (): Promise<string | null> => {
    try {
      await api.clearMessages(characterId);
      setMessages([]);
      setHasMore(false);
      setError(null);
      setNotice(null);
      return null;
    } catch (e) {
      return errorMessage(e);
    }
  }, [characterId]);

  const dismissError = useCallback(() => setError(null), []);
  const dismissNotice = useCallback(() => setNotice(null), []);

  return {
    messages,
    loading,
    loadingOlder,
    hasMore,
    sending,
    error,
    notice,
    audioBusyId,
    loadOlder,
    send,
    generateAudio,
    clear,
    dismissError,
    dismissNotice,
  };
}
