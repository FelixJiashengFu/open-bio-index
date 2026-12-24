import { useCallback, useEffect, useRef, useState } from 'react';
import { DEFAULT_FILTERS } from '../data/searchEngine';
import type {
  Lang,
  FilterState,
  FreshnessFilter,
  QuickPreset,
  SortKey,
  StarBucket,
  ViewMode,
  ViewTab,
} from '../types/catalog';

import { MAX_COMPARE, uniqueNames } from '../data/library';

export { DEFAULT_FILTERS };

const VALID_PRESETS = new Set<QuickPreset>([
  'all',
  'beyond-github',
  'niche',
  'new',
  'active90',
  'joss',
  'systems',
  'awesome',
]);
const VALID_STARS = new Set<StarBucket>(['all', '500+', '100-499', '20-99', '1-19']);
const VALID_FRESHNESS = new Set<FreshnessFilter>(['all', '30d', '180d', '365d']);
const VALID_SORTS = new Set<SortKey>(['quality', 'stars', 'citations', 'pushed', 'rising', 'created', 'name']);
const VALID_VIEWS = new Set<ViewMode>(['list', 'grid']);
const VALID_TABS = new Set<ViewTab>(['catalog', 'weekly', 'insights', 'collections', 'library', 'compare']);

function pickEnum<T extends string>(raw: string | null, allowed: Set<T>, fallback: T): T {
  return raw && allowed.has(raw as T) ? (raw as T) : fallback;
}

// Local file origins disallow query-string history changes. Store offline state in the fragment.
export function entryParams() {
  const { protocol, search, hash } = window.location;
  return new URLSearchParams(protocol === 'file:' && hash.startsWith('#?') ? hash.slice(1) : search);
}

export function readRoute(sp = entryParams()) {
  const rawPage = Number(sp.get('page'));
  const rawPs = Number(sp.get('ps'));

  return {
    picked: uniqueNames(sp.getAll('pick')).slice(0, MAX_COMPARE),
    collection: sp.get('set') || '',
    detail: sp.get('tool') || '',
    tab: pickEnum(sp.get('tab'), VALID_TABS, 'catalog'),
    filters: {
      q: sp.get('q') || '',
      domain: sp.get('domain') || '',
      sub: sp.get('sub') || '',
      platform: sp.get('plat') || '',
      preset: pickEnum(sp.get('preset'), VALID_PRESETS, 'all'),
      lang: sp.get('lang') || '',
      stars: pickEnum(sp.get('stars'), VALID_STARS, 'all'),
      freshness: pickEnum(sp.get('fresh'), VALID_FRESHNESS, 'all'),
      hideArchived: sp.get('arch') !== '0',
      source: sp.get('src') || '',
      license: sp.get('lic') || '',
      sort: pickEnum(sp.get('sort'), VALID_SORTS, 'quality'),
      viewMode: pickEnum(sp.get('view'), VALID_VIEWS, 'list'),
      page: Number.isFinite(rawPage) && rawPage >= 1 ? Math.floor(rawPage) : 1,
      pageSize: [30, 60, 100].includes(rawPs) ? rawPs : 30,
    } satisfies FilterState,
  };
}

export function searchParams(filters: FilterState) {
  const sp = new URLSearchParams();
  if (filters.q) sp.set('q', filters.q);
  if (filters.domain) sp.set('domain', filters.domain);
  if (filters.sub) sp.set('sub', filters.sub);
  if (filters.platform) sp.set('plat', filters.platform);
  if (filters.preset !== 'all') sp.set('preset', filters.preset);
  if (filters.lang) sp.set('lang', filters.lang);
  if (filters.stars !== 'all') sp.set('stars', filters.stars);
  if (filters.freshness !== 'all') sp.set('fresh', filters.freshness);
  if (!filters.hideArchived) sp.set('arch', '0');
  if (filters.source) sp.set('src', filters.source);
  if (filters.license) sp.set('lic', filters.license);
  if (filters.sort !== 'quality') sp.set('sort', filters.sort);
  if (filters.viewMode !== 'list') sp.set('view', filters.viewMode);
  if (filters.page > 1) sp.set('page', String(filters.page));
  if (filters.pageSize !== 30) sp.set('ps', String(filters.pageSize));

  return sp;
}

export function compareParams(names: string[]) {
  const sp = new URLSearchParams({ tab: 'compare' });
  names.forEach(name => sp.append('pick', name));
  return sp;
}

export function useUrlFilters(lang: Lang) {
  const [urlState, setUrlState] = useState(() => readRoute());
  const { filters, tab, picked, detail, collection } = urlState;
  const previousTab = useRef(tab);

  useEffect(() => {
    const onPopState = () => {
      const route = readRoute();
      previousTab.current = route.tab;
      setUrlState(prev => ({ ...route, picked: route.tab === 'compare' ? route.picked : prev.picked }));
    };
    window.addEventListener('popstate', onPopState);
    return () => window.removeEventListener('popstate', onPopState);
  }, []);

  useEffect(() => {
    const sp = searchParams(filters);
    if (tab !== 'catalog') sp.set('tab', tab);
    if (tab === 'collections' && collection) sp.set('set', collection);
    if (tab === 'compare') picked.forEach(name => sp.append('pick', name));
    if (detail) sp.set('tool', detail);
    if (lang === 'en') sp.set('ui', lang);
    const qs = sp.toString();
    const offline = window.location.protocol === 'file:';
    const nextUrl = offline ? '#?' + qs : window.location.pathname + (qs ? '?' + qs : '') + window.location.hash;
    const current = offline ? window.location.hash : window.location.pathname + window.location.search + window.location.hash;
    if (nextUrl !== current && !(offline && !current && !qs)) {
      // Keep view changes navigable, without adding history for each keystroke.
      if (previousTab.current !== tab) window.history.pushState(null, '', nextUrl);
      else window.history.replaceState(null, '', nextUrl);
    }
    previousTab.current = tab;
  }, [filters, tab, detail, picked, collection, lang]);

  const setPicked = useCallback((names: string[]) => {
    setUrlState(prev => ({ ...prev, picked: uniqueNames(names).slice(0, MAX_COMPARE) }));
  }, []);

  const setDetail = useCallback((name: string) => {
    setUrlState(prev => ({ ...prev, detail: name }));
  }, []);

  const setCollection = useCallback((id: string) => {
    setUrlState(prev => ({ ...prev, collection: id }));
  }, []);

  const updateFilters = useCallback((patch: Partial<FilterState>, resetPage = true) => {
    setUrlState((prev) => ({
      ...prev,
      filters: {
        ...prev.filters,
        ...patch,
        page: resetPage ? 1 : patch.page ?? prev.filters.page,
      },
    }));
  }, []);

  const setActiveTab = useCallback((nextTab: ViewTab) => {
    setUrlState((prev) => (prev.tab === nextTab ? prev : { ...prev, tab: nextTab, detail: '' }));
  }, []);

  const resetFilters = useCallback(() => {
    setUrlState((prev) => ({ ...prev, filters: DEFAULT_FILTERS }));
  }, []);

  return { filters, activeTab: tab, setActiveTab, updateFilters, resetFilters,
    detail, setDetail, collection, setCollection, picked, setPicked };
}
