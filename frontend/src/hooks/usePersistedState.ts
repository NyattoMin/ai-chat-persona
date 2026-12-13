'use client';

import { useCallback, useState } from 'react';

/** useState có lưu vào localStorage. Chỉ dùng trong component được render sau khi trang đã tải xong. */
export function usePersistedState<T>(key: string, initial: T): [T, (value: T) => void] {
  const [state, setState] = useState<T>(() => {
    if (typeof window === 'undefined') return initial;
    try {
      const raw = window.localStorage.getItem(key);
      return raw === null ? initial : (JSON.parse(raw) as T);
    } catch {
      return initial;
    }
  });

  const set = useCallback(
    (value: T) => {
      setState(value);
      try {
        window.localStorage.setItem(key, JSON.stringify(value));
      } catch {
        // localStorage bị chặn: bỏ qua, chỉ mất việc ghi nhớ
      }
    },
    [key],
  );

  return [state, set];
}
