import { useCallback, useEffect, useRef, useState } from 'react';
import {
  fetchFullCatalogData,
  fetchInitialCatalogData,
  type LoadedCatalog,
} from '../data/loadCatalog';
import type { WeeklyChangelog } from '../types/catalog';

interface CatalogState {
  catalog: LoadedCatalog | null;
  changelog: WeeklyChangelog | null;
  previewing: boolean;
  error: string | null;
}

const EMPTY: CatalogState = { catalog: null, changelog: null, previewing: false, error: null };

export function useCatalog(enablePreview = true) {
  const [state, setState] = useState<CatalogState>(EMPTY);
  const abortRef = useRef<AbortController | null>(null);
  const previewOnMount = useRef(enablePreview);

  const load = useCallback(async (requestPreview: boolean) => {
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    setState(EMPTY);
    try {
      const data = await fetchCatalogData(controller.signal, requestPreview ? (catalog) => {
        setState({ ...EMPTY, catalog, previewing: true });
      } : undefined);
      if (controller.signal.aborted) return;
      setState({ ...EMPTY, ...data });
    } catch (e) {
      if (controller.signal.aborted) return;
      setState({ ...EMPTY, error: e instanceof Error ? e.message : String(e) });
    }
  }, []);

  useEffect(() => {
    void load(previewOnMount.current);
    return () => {
      abortRef.current?.abort();
    };
  }, [load]);

  const reload = useCallback(() => load(enablePreview), [load, enablePreview]);
  // Navigating while the full catalog is pending must neither restart its download
  // nor expose a partial result to a search, export, shared link or insights page.
  const visible = state.previewing && !enablePreview ? EMPTY : state;
  return { ...visible, loading: !visible.catalog && visible.error === null, reload };
}
