import { accentFor } from '@/lib/accent';

interface AvatarProps {
  id: number;
  name: string;
  size?: 'sm' | 'md';
}

export default function Avatar({ id, name, size = 'md' }: AvatarProps) {
  const initial = Array.from(name.trim())[0]?.toUpperCase() ?? '?';
  const sizeCls = size === 'sm' ? 'h-8 w-8 text-sm' : 'h-10 w-10 text-base';
  return (
    <span
      aria-hidden="true"
      className={`flex shrink-0 items-center justify-center rounded-full font-semibold ${sizeCls} ${accentFor(id).avatar}`}
    >
      {initial}
    </span>
  );
}
