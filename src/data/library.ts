import type { RepoRecord } from '../types/catalog';

export const STORAGE_KEY = 'open-bio-index.library.v1';
export const MAX_COMPARE = 4;
export interface Library {
  names: string[];
  searches: string[];
  notes: Record<string, string>;
}

export function uniqueNames(list: unknown): string[] {
  if (!Array.isArray(list)) return [];
  return [...new Set(list.filter((s): s is string => typeof s === 'string' && s.length > 0)
    .map(s => s.toLowerCase()))];
}

export function parseLibrary(raw: string | null): Library {
  const stored = JSON.parse(raw ?? '{}');
  const names = uniqueNames(stored?.names);
  const searches: string[] = Array.isArray(stored?.searches)
    ? stored.searches.filter((q: unknown) => typeof q === 'string' && q) : [];
  const notes = Object.fromEntries(names.flatMap(name => {
    const text = stored?.notes?.[name];
    return typeof text === 'string' ? [[name, text.slice(0, 1000)]] : [];
  }));
  return { names, searches: [...new Set(searches)], notes };
}

export function toggleEntry(library: Library, key: 'names' | 'searches', value: string): Library {
  const items = library[key];
  const removing = items.includes(value);
  const next = { ...library, [key]: removing ? items.filter(x => x !== value) : [value, ...items] };
  if (removing && key === 'names') {
    next.notes = { ...library.notes };
    delete next.notes[value];
  }
  return next;
}

export function resolveNames(names: string[], byName: Map<string, RepoRecord>) {
  return names.flatMap(name => byName.get(name.toLowerCase()) ?? []);
}
