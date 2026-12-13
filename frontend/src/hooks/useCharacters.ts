'use client';

import { useCallback, useEffect, useState } from 'react';
import { api } from '@/lib/api';
import { errorMessage } from '@/lib/format';
import type { Character } from '@/types/persona';

export function useCharacters() {
  const [characters, setCharacters] = useState<Character[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      setCharacters(await api.listCharacters());
      setError(null);
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const retry = useCallback(() => {
    setLoading(true);
    void load();
  }, [load]);

  /** Cập nhật danh sách bằng dữ liệu server trả về, không cần tải lại. */
  const upsert = useCallback((c: Character) => {
    setCharacters((prev) => (prev.some((x) => x.id === c.id) ? prev.map((x) => (x.id === c.id ? c : x)) : [c, ...prev]));
  }, []);

  const remove = useCallback((id: number) => {
    setCharacters((prev) => prev.filter((x) => x.id !== id));
  }, []);

  return { characters, loading, error, retry, upsert, remove };
}
