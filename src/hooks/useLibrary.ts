import { useEffect, useState } from 'react';
import { type Library, parseLibrary, STORAGE_KEY, toggleEntry } from '../data/library';
import type { Lang } from '../types/catalog';

function read() {
  try {
    return { data: parseLibrary(localStorage.getItem(STORAGE_KEY)), temporary: false };
  } catch {
    return { data: parseLibrary(null), temporary: true };
  }
}

export function useLibrary(lang: Lang) {
  const [state, setState] = useState(read);
  useEffect(() => {
    const sync = (event: StorageEvent) => {
      if (!state.temporary && (event.key === STORAGE_KEY || event.key === null)) setState(read());
    };
    window.addEventListener('storage', sync);
    return () => window.removeEventListener('storage', sync);
  }, [state.temporary]);

  function commit(data: Library) {
    let temporary = state.temporary;
    if (!temporary) {
      try { localStorage.setItem(STORAGE_KEY, JSON.stringify(data)); }
      catch { temporary = true; }
    }
    setState({ data, temporary });
  }

  function toggleSaved(name: string) {
    if (state.data.notes[name] && !window.confirm(lang === 'zh'
      ? '取消收藏也会删除这条笔记。继续吗？' : 'Removing this bookmark also deletes its note. Continue?')) return;
    commit(toggleEntry(state.data, 'names', name));
  }

  return {
    ...state.data, temporary: state.temporary, toggleSaved,
    toggleSearch: (query: string) => commit(toggleEntry(state.data, 'searches', query)),
    editNote: (name: string, text: string) => {
      commit({ ...state.data, notes: { ...state.data.notes, [name]: text.slice(0, 1000) } });
    },
  };
}
