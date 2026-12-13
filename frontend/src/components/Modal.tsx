'use client';

import { X } from 'lucide-react';
import { useCallback, useEffect, useRef, useState, type ReactNode } from 'react';

/** Phải khớp thời lượng animation đóng trong globals.css (modal-fade-out / modal-pop-out). */
const EXIT_MS = 150;

interface ModalProps {
  title: string;
  onClose: () => void;
  /** Đang xử lý: khóa việc đóng bằng Esc / bấm nền / nút X. */
  busy?: boolean;
  wide?: boolean;
  footer?: ReactNode;
  children: ReactNode;
}

export default function Modal({ title, onClose, busy = false, wide = false, footer, children }: ModalProps) {
  const [closing, setClosing] = useState(false);
  const timer = useRef<number | undefined>(undefined);

  // Mọi cách đóng do người dùng bấm (Esc, nền, nút X, Hủy) đều đi qua đây: chạy animation đóng
  // rồi mới gọi onClose để gỡ hộp thoại. Nếu bật "giảm chuyển động" thì đóng ngay.
  const requestClose = useCallback(() => {
    if (busy || closing) return;
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      onClose();
      return;
    }
    setClosing(true);
    timer.current = window.setTimeout(onClose, EXIT_MS);
  }, [busy, closing, onClose]);

  useEffect(() => () => window.clearTimeout(timer.current), []);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') requestClose();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [requestClose]);

  return (
    <div
      data-closing={closing}
      className="modal-overlay fixed inset-0 z-50 flex items-end justify-center bg-slate-900/40 sm:items-center sm:p-4"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) requestClose();
      }}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-label={title}
        className={`modal-panel flex max-h-[92dvh] w-full flex-col rounded-t-2xl bg-white shadow-xl sm:rounded-2xl ${
          wide ? 'sm:max-w-2xl' : 'sm:max-w-md'
        }`}
      >
        <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4">
          <h2 className="text-base font-semibold text-slate-900">{title}</h2>
          <button
            type="button"
            onClick={requestClose}
            disabled={busy}
            aria-label="Đóng"
            className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-slate-900/40 disabled:opacity-40"
          >
            <X className="h-5 w-5" />
          </button>
        </div>
        <div className="flex-1 overflow-y-auto px-5 py-4">{children}</div>
        {footer && <div className="flex justify-end gap-2 border-t border-slate-200 px-5 py-3">{footer}</div>}
      </div>
    </div>
  );
}
