import { createContext, useContext, useState } from 'react';
import { Bookmark, Check, Columns2, Link2 } from 'lucide-react';
import { MAX_COMPARE } from '../data/library';
import type { Lang, RepoRecord } from '../types/catalog';
import type { useLibrary } from '../hooks/useLibrary';

export interface Selection {
  library: ReturnType<typeof useLibrary>;
  picked: string[];
  setPicked: (names: string[]) => void;
  lang: Lang;
}

export const SelectionContext = createContext<Selection | null>(null);

export function useSelection() {
  const context = useContext(SelectionContext);
  if (!context) throw new Error('Missing SelectionContext');
  return context;
}

export function ToolActions({ repo }: { repo: RepoRecord }) {
  const { library, picked, setPicked, lang } = useSelection();
  const zh = lang === 'zh';
  const name = repo.fullNameLower;
  const saved = library.names.includes(name);
  const comparing = picked.includes(name);
  const full = !comparing && picked.length >= MAX_COMPARE;
  const save = zh ? '收藏' : 'Save';
  const compare = zh ? '对比' : 'Compare';
  const limit = zh ? '最多同时对比 4 个工具' : 'Compare up to 4 tools';
  return (
    <div className="tool-actions">
      <button type="button" className="action" aria-label={(saved ? (zh ? '已收藏' : 'Saved') : save) + ' ' + repo.fullName} aria-pressed={saved}
        onClick={() => library.toggleSaved(name)}>
        <Bookmark size={15} fill={saved ? 'currentColor' : 'none'} aria-hidden />
        {saved ? (zh ? '已收藏' : 'Saved') : save}
      </button>
      <button type="button" className="action" disabled={full} aria-pressed={comparing}
        title={full ? limit : undefined} aria-label={(full ? limit : compare) + ' ' + repo.fullName}
        onClick={() => setPicked(comparing ? picked.filter(n => n !== name) : [...picked, name])}>
        {comparing ? <Check size={15} aria-hidden /> : <Columns2 size={15} aria-hidden />}
        {compare}
      </button>
    </div>
  );
}

export function Share({ params }: { params: URLSearchParams }) {
  const { lang } = useSelection();
  const [state, setState] = useState<'ready' | 'copied' | 'manual'>('ready');
  // A local file URL identifies the reader's device and cannot be shared with other readers.
  if (typeof window === 'undefined' || window.location.protocol === 'file:') return null;
  const url = new URL(window.location.href);
  url.hash = '';
  url.search = params.toString();
  url.searchParams.set('ui', lang);
  const zh = lang === 'zh';
  return (
    <>
      <button type="button" className="action" onClick={async () => {
        try {
          await navigator.clipboard.writeText(url.href);
          setState('copied');
          setTimeout(() => setState('ready'), 1800);
        } catch { setState('manual'); }
      }}>
        <Link2 size={15} aria-hidden />
        <span aria-live="polite">{state === 'copied' ? (zh ? '已复制' : 'Copied') : (zh ? '复制链接' : 'Copy link')}</span>
      </button>
      {state === 'manual' && <input aria-label={zh ? '手动复制链接' : 'Copy link manually'} className="link-fallback"
        readOnly autoFocus value={url.href} onFocus={event => event.currentTarget.select()} />}
    </>
  );
}
