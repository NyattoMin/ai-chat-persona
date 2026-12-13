import { CircleAlert, X } from 'lucide-react';
import type { ReactNode } from 'react';

interface BannerProps {
  tone: 'error' | 'warning';
  children: ReactNode;
  onDismiss?: () => void;
}

export default function Banner({ tone, children, onDismiss }: BannerProps) {
  const toneCls =
    tone === 'error' ? 'border-rose-200 bg-rose-50 text-rose-900' : 'border-amber-200 bg-amber-50 text-amber-900';
  return (
    <div role="alert" className={`flex items-start gap-2 rounded-lg border px-3 py-2 text-sm ${toneCls}`}>
      <CircleAlert className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
      <div className="min-w-0 flex-1 break-words">{children}</div>
      {onDismiss && (
        <button
          type="button"
          onClick={onDismiss}
          aria-label="Đóng thông báo"
          className="rounded p-0.5 hover:bg-black/5 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-slate-900/40"
        >
          <X className="h-4 w-4" />
        </button>
      )}
    </div>
  );
}
