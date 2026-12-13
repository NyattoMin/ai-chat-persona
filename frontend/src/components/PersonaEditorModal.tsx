'use client';

import { LoaderCircle, Trash2, Upload } from 'lucide-react';
import { useState, type ChangeEvent, type FormEvent, type ReactNode } from 'react';
import Banner from '@/components/Banner';
import Modal from '@/components/Modal';
import { api } from '@/lib/api';
import { ALLOWED_VOICE_EXT, DEFAULT_SPEAKER, LANGUAGE_LABELS, MAX_VOICE_MB, SPEAKERS } from '@/lib/constants';
import { errorMessage, formatSize } from '@/lib/format';
import type { Character, CharacterPayload, Provider, TTSLanguage } from '@/types/persona';

interface PersonaEditorModalProps {
  /** null = tạo nhân vật mới. */
  character: Character | null;
  onClose: () => void;
  /** Gọi mỗi khi server trả về dữ liệu nhân vật mới (sau lưu, sau tải/xóa giọng). */
  onSaved: (character: Character) => void;
}

interface FormState {
  name: string;
  description: string;
  personality: string;
  context: string;
  background: string;
  systemPrompt: string;
  plain: boolean;
  provider: Provider;
  modelName: string;
  ttsLanguage: TTSLanguage;
  speakerKey: string;
}

const LANGUAGES = Object.keys(LANGUAGE_LABELS) as TTSLanguage[];

const inputCls =
  'w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-slate-900 focus:outline-none focus:ring-2 focus:ring-slate-900/10 disabled:bg-slate-100 disabled:text-slate-400';

function initialForm(c: Character | null): FormState {
  const language: TTSLanguage = c?.tts_language ?? 'EN';
  return {
    name: c?.name ?? '',
    description: c?.description ?? '',
    personality: c?.personality ?? '',
    context: c?.context ?? '',
    background: c?.background ?? '',
    systemPrompt: c?.system_prompt ?? '',
    plain: c ? c.is_plain_mode : false,
    provider: c?.provider ?? 'local',
    modelName: c?.model_name ?? '',
    ttsLanguage: language,
    speakerKey: c?.speaker_key ?? DEFAULT_SPEAKER[language],
  };
}

/** Chuỗi trống -> null (backend cũng coi chuỗi trống là null). */
function orNull(value: string): string | null {
  const t = value.trim();
  return t === '' ? null : t;
}

function Field({ label, hint, children }: { label: string; hint?: string; children: ReactNode }) {
  return (
    <label className="block">
      <span className="mb-1 block text-sm font-medium text-slate-800">{label}</span>
      {children}
      {hint && <span className="mt-1 block text-xs text-slate-500">{hint}</span>}
    </label>
  );
}

export default function PersonaEditorModal({ character, onClose, onSaved }: PersonaEditorModalProps) {
  const [form, setForm] = useState<FormState>(() => initialForm(character));
  // Sau lần lưu đầu tiên, các lần lưu sau là cập nhật (tránh tạo trùng nếu bước giọng nói thất bại).
  const [current, setCurrent] = useState<Character | null>(character);
  const [voiceFile, setVoiceFile] = useState<File | null>(null);
  const [voiceError, setVoiceError] = useState<string | null>(null);
  const [removeVoice, setRemoveVoice] = useState(false);
  const [saving, setSaving] = useState(false);
  const [status, setStatus] = useState('');
  const [error, setError] = useState<string | null>(null);

  const isEdit = current !== null;

  function set<K extends keyof FormState>(key: K, value: FormState[K]) {
    setForm((prev) => ({ ...prev, [key]: value }));
  }

  function handleLanguage(language: TTSLanguage) {
    setForm((prev) => ({ ...prev, ttsLanguage: language, speakerKey: DEFAULT_SPEAKER[language] }));
  }

  function handleFile(e: ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0] ?? null;
    setVoiceError(null);
    if (!file) {
      setVoiceFile(null);
      return;
    }
    const ext = file.name.slice(file.name.lastIndexOf('.')).toLowerCase();
    if (!ALLOWED_VOICE_EXT.includes(ext)) {
      setVoiceFile(null);
      setVoiceError(`Chỉ hỗ trợ file ${ALLOWED_VOICE_EXT.join(', ')}.`);
      e.target.value = '';
      return;
    }
    if (file.size > MAX_VOICE_MB * 1024 * 1024) {
      setVoiceFile(null);
      setVoiceError(`File ${formatSize(file.size)} vượt giới hạn ${MAX_VOICE_MB} MB. Hãy dùng đoạn ngắn hơn (6–30 giây là đủ).`);
      e.target.value = '';
      return;
    }
    setVoiceFile(file);
    setRemoveVoice(false);
  }

  async function handleSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError(null);

    if (form.name.trim() === '') {
      setError('Hãy nhập tên nhân vật.');
      return;
    }
    if (!form.plain && form.personality.trim() === '' && form.context.trim() === '') {
      setError('Chế độ nhập vai cần ít nhất tính cách hoặc bối cảnh. Hoặc bật “LLM thuần túy” để nhân vật trả lời như trợ lý thông thường.');
      return;
    }

    const payload: CharacterPayload = {
      name: form.name.trim(),
      description: orNull(form.description),
      personality: form.plain ? null : orNull(form.personality),
      context: form.plain ? null : orNull(form.context),
      background: orNull(form.background),
      system_prompt: orNull(form.systemPrompt),
      provider: form.provider,
      model_name: orNull(form.modelName),
      tts_language: form.ttsLanguage,
      speaker_key: form.speakerKey,
    };

    setSaving(true);
    try {
      setStatus('Đang lưu nhân vật…');
      let saved = current ? await api.updateCharacter(current.id, payload) : await api.createCharacter(payload);
      setCurrent(saved);
      onSaved(saved);

      if (voiceFile) {
        setStatus('Đang xử lý giọng mẫu, có thể mất vài chục giây…');
        saved = await api.uploadVoice(saved.id, voiceFile);
        setCurrent(saved);
        setVoiceFile(null);
        onSaved(saved);
      } else if (removeVoice && saved.has_voice_sample) {
        setStatus('Đang xóa giọng mẫu…');
        saved = await api.deleteVoice(saved.id);
        setCurrent(saved);
        setRemoveVoice(false);
        onSaved(saved);
      }
      onClose();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setSaving(false);
      setStatus('');
    }
  }

  const hasVoice = current?.has_voice_sample ?? false;
  const speakers = SPEAKERS[form.ttsLanguage];

  return (
    <Modal
      title={isEdit ? `Sửa nhân vật: ${current?.name ?? ''}` : 'Tạo nhân vật mới'}
      onClose={onClose}
      busy={saving}
      wide
      footer={
        <>
          <button
            type="button"
            onClick={onClose}
            disabled={saving}
            className="rounded-lg px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-slate-900/40 disabled:opacity-50"
          >
            Hủy
          </button>
          <button
            type="submit"
            form="persona-form"
            disabled={saving}
            className="inline-flex items-center gap-2 rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-800 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-slate-900/40 disabled:opacity-60"
          >
            {saving && <LoaderCircle className="h-4 w-4 animate-spin motion-reduce:animate-none" aria-hidden="true" />}
            {isEdit ? 'Lưu thay đổi' : 'Tạo nhân vật'}
          </button>
        </>
      }
    >
      <form id="persona-form" onSubmit={(e) => void handleSubmit(e)} className="space-y-6">
        {error && <Banner tone="error">{error}</Banner>}
        {saving && status !== '' && (
          <p role="status" className="text-sm text-slate-600">
            {status}
          </p>
        )}

        <section className="space-y-4">
          <Field label="Tên nhân vật">
            <input className={inputCls} value={form.name} onChange={(e) => set('name', e.target.value)} maxLength={100} placeholder="Ví dụ: Linh" autoFocus />
          </Field>
          <Field label="Mô tả ngắn" hint="Hiện bên dưới tên trong danh sách nhân vật.">
            <input className={inputCls} value={form.description} onChange={(e) => set('description', e.target.value)} maxLength={500} placeholder="Ví dụ: Cô bạn thân hay đùa" />
          </Field>
        </section>

        <section className="space-y-4">
          <label className="flex items-start gap-3 rounded-lg border border-slate-200 bg-slate-50 px-3 py-3">
            <input type="checkbox" checked={form.plain} onChange={(e) => set('plain', e.target.checked)} className="mt-0.5 h-4 w-4 accent-slate-900" />
            <span>
              <span className="block text-sm font-medium text-slate-900">LLM thuần túy</span>
              <span className="block text-xs text-slate-500">
                Bỏ qua tính cách và bối cảnh, nhân vật trả lời như một trợ lý thông thường.
              </span>
            </span>
          </label>

          <Field label="Tính cách">
            <textarea className={inputCls} rows={3} value={form.personality} onChange={(e) => set('personality', e.target.value)} disabled={form.plain} maxLength={4000} placeholder="Vui vẻ, hay trêu chọc, quan tâm người khác" />
          </Field>
          <Field label="Bối cảnh">
            <textarea className={inputCls} rows={2} value={form.context} onChange={(e) => set('context', e.target.value)} disabled={form.plain} maxLength={4000} placeholder="Đang trò chuyện với bạn thân sau giờ học" />
          </Field>
          <Field label="Kiến thức nền">
            <textarea className={inputCls} rows={2} value={form.background} onChange={(e) => set('background', e.target.value)} maxLength={8000} placeholder="Sinh viên năm 3, thích nhiếp ảnh" />
          </Field>
          <Field label="Chỉ dẫn cốt lõi" hint="Quy tắc nhân vật luôn tuân theo. Với giọng nói, nên yêu cầu trả lời bằng ngôn ngữ của giọng đọc (ví dụ: Always reply in English).">
            <textarea className={inputCls} rows={2} value={form.systemPrompt} onChange={(e) => set('systemPrompt', e.target.value)} maxLength={8000} placeholder="Nói chuyện tự nhiên, câu ngắn gọn." />
          </Field>
        </section>

        <section className="space-y-4">
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Nguồn mô hình">
              <select className={inputCls} value={form.provider} onChange={(e) => set('provider', e.target.value as Provider)}>
                <option value="local">Local (Ollama)</option>
                <option value="cloud" disabled>
                  Cloud API (chưa hỗ trợ)
                </option>
              </select>
            </Field>
            <Field label="Tên model" hint="Để trống để dùng model mặc định.">
              <input className={inputCls} value={form.modelName} onChange={(e) => set('modelName', e.target.value)} maxLength={200} placeholder="qwen2.5:3b-instruct-q4_K_M" />
            </Field>
          </div>
        </section>

        <section className="space-y-4">
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Ngôn ngữ giọng đọc" hint="Chưa hỗ trợ tiếng Việt.">
              <select className={inputCls} value={form.ttsLanguage} onChange={(e) => handleLanguage(e.target.value as TTSLanguage)}>
                {LANGUAGES.map((l) => (
                  <option key={l} value={l}>
                    {LANGUAGE_LABELS[l]} ({l})
                  </option>
                ))}
              </select>
            </Field>
            <Field label="Giọng nền">
              <select className={inputCls} value={form.speakerKey} onChange={(e) => set('speakerKey', e.target.value)}>
                {speakers.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </Field>
          </div>

          <div className="rounded-lg border border-slate-200 px-3 py-3">
            <p className="text-sm font-medium text-slate-900">Giọng mẫu để nhân bản</p>
            <p className="mt-0.5 text-xs text-slate-500">
              File {ALLOWED_VOICE_EXT.join(', ')}, tối đa {MAX_VOICE_MB} MB. Tốt nhất 6–30 giây, một người nói, ít tạp âm.
            </p>

            {hasVoice && !voiceFile && (
              <div className="mt-3 flex items-center justify-between gap-3 text-sm">
                <span className={removeVoice ? 'text-slate-400 line-through' : 'text-slate-700'}>Nhân vật đã có giọng mẫu</span>
                <button
                  type="button"
                  onClick={() => setRemoveVoice((v) => !v)}
                  className="inline-flex items-center gap-1.5 rounded-md px-2 py-1 text-xs font-medium text-slate-600 hover:bg-slate-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-slate-900/40"
                >
                  <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                  {removeVoice ? 'Giữ lại giọng mẫu' : 'Xóa giọng mẫu khi lưu'}
                </button>
              </div>
            )}

            <label className="mt-3 flex cursor-pointer items-center gap-3 rounded-lg border border-dashed border-slate-300 px-3 py-3 text-sm text-slate-600 hover:bg-slate-50 focus-within:ring-2 focus-within:ring-slate-900/30">
              <Upload className="h-4 w-4 shrink-0" aria-hidden="true" />
              <span className="min-w-0 flex-1 truncate">
                {voiceFile ? `${voiceFile.name} (${formatSize(voiceFile.size)})` : hasVoice ? 'Chọn file để thay giọng mẫu' : 'Chọn file giọng mẫu'}
              </span>
              <input type="file" accept={ALLOWED_VOICE_EXT.join(',')} onChange={handleFile} className="sr-only" />
            </label>
            {voiceError && <p className="mt-2 text-xs text-rose-700">{voiceError}</p>}
          </div>
        </section>
      </form>
    </Modal>
  );
}
