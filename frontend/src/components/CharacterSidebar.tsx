'use client';

import { Mic, Plus } from 'lucide-react';
import Avatar from '@/components/Avatar';
import type { Character } from '@/types/persona';

interface CharacterSidebarProps {
  characters: Character[];
  selectedId: number | null;
  open: boolean;
  onSelect: (id: number) => void;
  onCreate: () => void;
  onClose: () => void;
}

export default function CharacterSidebar({ characters, selectedId, open, onSelect, onCreate, onClose }: CharacterSidebarProps) {
  return (
    <>
      {open && <div className="fixed inset-0 z-30 bg-slate-900/30 md:hidden" onClick={onClose} aria-hidden="true" />}
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-72 flex-col border-r border-slate-200 bg-slate-50 transition-transform motion-reduce:transition-none md:static md:translate-x-0 ${
          open ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="flex items-center justify-between px-4 py-4">
          <h1 className="text-base font-semibold text-slate-900">Nhân vật</h1>
          <button
            type="button"
            onClick={onCreate}
            className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3 py-1.5 text-sm font-medium text-white hover:bg-slate-800 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-slate-900/40"
          >
            <Plus className="h-4 w-4" aria-hidden="true" />
            Tạo mới
          </button>
        </div>

        <nav aria-label="Danh sách nhân vật" className="flex-1 overflow-y-auto px-2 pb-4">
          <ul className="space-y-1">
            {characters.map((c) => {
              const active = c.id === selectedId;
              return (
                <li key={c.id}>
                  <button
                    type="button"
                    onClick={() => onSelect(c.id)}
                    aria-current={active ? 'true' : undefined}
                    className={`flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-slate-900/40 ${
                      active ? 'bg-white shadow-sm ring-1 ring-slate-200' : 'hover:bg-slate-100'
                    }`}
                  >
                    <Avatar id={c.id} name={c.name} />
                    <span className="min-w-0 flex-1">
                      <span className="block truncate text-sm font-medium text-slate-900">{c.name}</span>
                      <span className="block truncate text-xs text-slate-500">
                        {c.description ?? (c.is_plain_mode ? 'Trợ lý LLM thuần túy' : 'Chưa có mô tả')}
                      </span>
                    </span>
                    {c.has_voice_sample && (
                      <Mic className="h-4 w-4 shrink-0 text-slate-400" role="img" aria-label="Có giọng riêng" />
                    )}
                  </button>
                </li>
              );
            })}
          </ul>
        </nav>
      </aside>
    </>
  );
}
