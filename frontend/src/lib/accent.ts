/**
 * Mỗi nhân vật có một màu riêng (avatar + bong bóng trả lời), để người dùng nhận ra
 * "đang nói chuyện với ai" ngay khi chuyển nhân vật. Dùng chuỗi lớp đầy đủ để Tailwind
 * nhìn thấy khi quét mã nguồn.
 */
export interface Accent {
  avatar: string;
  bubble: string;
  dot: string;
}

const ACCENTS: readonly Accent[] = [
  { avatar: 'bg-teal-100 text-teal-800', bubble: 'border-teal-200 bg-teal-50', dot: 'bg-teal-500' },
  { avatar: 'bg-violet-100 text-violet-800', bubble: 'border-violet-200 bg-violet-50', dot: 'bg-violet-500' },
  { avatar: 'bg-amber-100 text-amber-800', bubble: 'border-amber-200 bg-amber-50', dot: 'bg-amber-500' },
  { avatar: 'bg-sky-100 text-sky-800', bubble: 'border-sky-200 bg-sky-50', dot: 'bg-sky-500' },
  { avatar: 'bg-rose-100 text-rose-800', bubble: 'border-rose-200 bg-rose-50', dot: 'bg-rose-500' },
  { avatar: 'bg-emerald-100 text-emerald-800', bubble: 'border-emerald-200 bg-emerald-50', dot: 'bg-emerald-500' },
];

const FALLBACK: Accent = {
  avatar: 'bg-slate-200 text-slate-700',
  bubble: 'border-slate-200 bg-slate-50',
  dot: 'bg-slate-500',
};

export function accentFor(id: number): Accent {
  return ACCENTS[Math.abs(id) % ACCENTS.length] ?? FALLBACK;
}
