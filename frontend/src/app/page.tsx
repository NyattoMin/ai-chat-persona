'use client';

import { CircleAlert, LoaderCircle, Plus } from 'lucide-react';
import { useState } from 'react';
import CharacterSidebar from '@/components/CharacterSidebar';
import ChatPanel from '@/components/ChatPanel';
import ConfirmDialog from '@/components/ConfirmDialog';
import PersonaEditorModal from '@/components/PersonaEditorModal';
import { useCharacters } from '@/hooks/useCharacters';
import { api } from '@/lib/api';
import { errorMessage } from '@/lib/format';
import type { Character } from '@/types/persona';

const STORAGE_KEY = 'persona.selectedCharacterId';

function readStoredId(): number | null {
  if (typeof window === 'undefined') return null;
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    const id = raw === null ? NaN : Number(raw);
    return Number.isInteger(id) ? id : null;
  } catch {
    return null;
  }
}

/** null = đóng; character = null nghĩa là tạo mới. */
type EditorState = { character: Character | null } | null;

export default function Home() {
  const { characters, loading, error, retry, upsert, remove } = useCharacters();
  const [selectedId, setSelectedId] = useState<number | null>(readStoredId);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [editor, setEditor] = useState<EditorState>(null);
  const [toDelete, setToDelete] = useState<Character | null>(null);
  const [deleting, setDeleting] = useState(false);
  const [deleteError, setDeleteError] = useState<string | null>(null);

  // Nhân vật đang chọn; nếu id đã lưu không còn tồn tại thì rơi về nhân vật đầu tiên.
  const selected = characters.find((c) => c.id === selectedId) ?? characters[0] ?? null;

  function select(id: number) {
    setSelectedId(id);
    setSidebarOpen(false);
    try {
      window.localStorage.setItem(STORAGE_KEY, String(id));
    } catch {
      // bỏ qua: chỉ mất việc ghi nhớ nhân vật đang chọn
    }
  }

  async function confirmDelete() {
    if (!toDelete) return;
    setDeleting(true);
    setDeleteError(null);
    try {
      await api.deleteCharacter(toDelete.id);
      remove(toDelete.id);
      setToDelete(null);
    } catch (e) {
      setDeleteError(errorMessage(e));
    } finally {
      setDeleting(false);
    }
  }

  if (loading) {
    return (
      <div className="flex h-dvh items-center justify-center gap-2 text-sm text-slate-500">
        <LoaderCircle className="h-5 w-5 animate-spin motion-reduce:animate-none" aria-hidden="true" />
        Đang tải nhân vật…
      </div>
    );
  }

  if (error && characters.length === 0) {
    return (
      <div className="flex h-dvh items-center justify-center p-6">
        <div className="max-w-md text-center">
          <CircleAlert className="mx-auto h-8 w-8 text-rose-600" aria-hidden="true" />
          <h1 className="mt-3 text-base font-semibold text-slate-900">Không tải được danh sách nhân vật</h1>
          <p className="mt-1 text-sm text-slate-600">{error}</p>
          <button
            type="button"
            onClick={retry}
            className="mt-4 rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-800 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-slate-900/40"
          >
            Thử lại
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="flex h-dvh overflow-hidden">
      <CharacterSidebar
        characters={characters}
        selectedId={selected?.id ?? null}
        open={sidebarOpen}
        onSelect={select}
        onCreate={() => setEditor({ character: null })}
        onClose={() => setSidebarOpen(false)}
      />

      <main className="min-w-0 flex-1">
        {selected ? (
          <ChatPanel
            key={selected.id}
            character={selected}
            onEdit={() => setEditor({ character: selected })}
            onDelete={() => {
              setDeleteError(null);
              setToDelete(selected);
            }}
            onOpenSidebar={() => setSidebarOpen(true)}
          />
        ) : (
          <div className="flex h-full items-center justify-center p-6">
            <div className="max-w-sm text-center">
              <h2 className="text-lg font-semibold text-slate-900">Chưa có nhân vật nào</h2>
              <p className="mt-1 text-sm text-slate-600">
                Tạo nhân vật đầu tiên để bắt đầu trò chuyện. Mỗi nhân vật có tính cách, lịch sử và giọng nói riêng.
              </p>
              <button
                type="button"
                onClick={() => setEditor({ character: null })}
                className="mt-4 inline-flex items-center gap-2 rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-800 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-slate-900/40"
              >
                <Plus className="h-4 w-4" aria-hidden="true" />
                Tạo nhân vật
              </button>
            </div>
          </div>
        )}
      </main>

      {editor && (
        <PersonaEditorModal
          key={editor.character?.id ?? 'new'}
          character={editor.character}
          onClose={() => setEditor(null)}
          onSaved={(c) => {
            upsert(c);
            select(c.id);
          }}
        />
      )}

      {toDelete && (
        <ConfirmDialog
          title={`Xóa nhân vật “${toDelete.name}”?`}
          message="Nhân vật cùng toàn bộ lịch sử trò chuyện, giọng mẫu và file giọng nói sẽ bị xóa vĩnh viễn."
          confirmLabel="Xóa nhân vật"
          busy={deleting}
          error={deleteError}
          onConfirm={() => void confirmDelete()}
          onCancel={() => setToDelete(null)}
        />
      )}
    </div>
  );
}
