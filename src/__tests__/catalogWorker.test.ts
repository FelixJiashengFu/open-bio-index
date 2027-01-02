// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from 'vitest';
import {
  hydrateCatalog,
  hydrateCatalogTimeSliced,
  hydrateRow,
  prepareHydrationContext,
} from '../data/catalogHydration';
import {
  createCatalogWorkerHandler,
  formatReposAsJson,
  type WorkerInboundMessage,
  type WorkerOutboundMessage,
} from '../data/catalogWorker';
import { resolveInsightsAnalytics } from '../data/insightsAnalytics';
import { fetchCatalogData, fetchFullCatalogData } from '../data/loadCatalog';
import { DEFAULT_FILTERS, exportReposAsCsv, filterAndSortRepos, findSimilarRepos } from '../data/searchEngine';
import type { CatalogMeta } from '../types/catalog';

function makeFixture(count: number) {
  const meta: CatalogMeta = {
    v: 2,
    generated_at: '2026-01-01T00:00:00Z',
    next_scheduled_sync: '2026-01-08T00:00:00Z',
    run_mode: 'full',
    total_repos: count,
    total_candidates_scanned: count,
    filtered_out_count: 0,
    weekly_new_count: 1,
    weekly_rising_count: 1,
    niche_gems_count: 1,
    domains: [
      {
        id: 'genomics',
        name_zh: '基因组学',
        name_en: 'Genomics',
        desc_zh: '基因组学',
        desc_en: 'Genomics',
        icon: 'cpu',
        count,
        subcategories: [{ id: 'seq', name_zh: '测序', name_en: 'Sequencing', count }],
      },
    ],
    platforms: [{ id: 'github', name_zh: 'GitHub', name_en: 'GitHub', count }],
    languages: [{ name: 'Python', count }],
    licenses: [{ name: 'MIT', count }],
    sources: ['github_search'],
    channel_stats: { github_search: count },
  };
  const rows = Array.from({ length: count }, (_, i) => [
    `org/bio-repo-${i}`,
    i % 10 === 0 ? `基因测序工具 ${i}` : `Bioinformatics package ${i}`,
    1000 - i,
    20 + i,
    0,
    0,
    5 + i,
    '2025-02-14',
    0,
    0,
    1,
    [0],
    1,
    ['genomics', 'dna'],
    'https://example.org',
    'v1.0.0',
    3,
    80,
    0,
    `https://github.com/org/bio-repo-${i}`,
    '',
  ]);
  return { meta, raw: { v: 2, fields: new Array(21).fill('f'), rows }, descZhMap: { 'org/bio-repo-0': '测序核心库' } };
}

function createInProcessMockWorker(
  raw: ReturnType<typeof makeFixture>['raw'],
  onOutbound?: (msg: WorkerOutboundMessage) => void,
  terminateSpy = vi.fn(),
) {
  return class MockWorker {
    onmessage: ((e: MessageEvent<WorkerOutboundMessage>) => void) | null = null;
    onerror: ((e: ErrorEvent) => void) | null = null;
    onmessageerror: (() => void) | null = null;
    terminate = terminateSpy;
    private handle = createCatalogWorkerHandler(
      (msg) => {
        onOutbound?.(msg);
        const cloned = structuredClone(msg);
        queueMicrotask(() => {
          this.onmessage?.({ data: cloned } as MessageEvent<WorkerOutboundMessage>);
        });
      },
      async () => structuredClone(raw),
    );
    postMessage(msg: WorkerInboundMessage) {
      this.handle(structuredClone(msg));
    }
  };
}

describe('worker-resident catalog queries & fallback hydration', () => {
  const originalWorker = globalThis.Worker;
  const originalFetch = globalThis.fetch;

  afterEach(() => {
    globalThis.Worker = originalWorker;
    globalThis.fetch = originalFetch;
    document.documentElement.removeAttribute('data-offline-catalog');
    document.querySelectorAll('script[id^="offline-"]').forEach((el) => el.remove());
  });

  it('produces identical LoadedCatalog from hydrateCatalog and hydrateCatalogTimeSliced', async () => {
    const { meta, raw, descZhMap } = makeFixture(1650);
    const sync = hydrateCatalog(meta, raw, descZhMap);
    const sliced = await hydrateCatalogTimeSliced(meta, raw, descZhMap);

    expect(sliced.repos).toEqual(sync.repos);
    expect(sliced.repoByNameLower.size).toBe(sync.repoByNameLower.size);
    expect(Array.from(sliced.textChunk)).toEqual(Array.from(sync.textChunk));
    expect(Array.from(sliced.textSlot)).toEqual(Array.from(sync.textSlot));
    expect(sliced.searchText.length).toBe(sync.searchText.length);
  });

  it('keeps catalog resident in Worker with zero bulk rows messages and serves full RPC parity', async () => {
    const { meta, raw, descZhMap } = makeFixture(30);
    const expected = hydrateCatalog(meta, raw, descZhMap);
    const outboundMessages: WorkerOutboundMessage[] = [];
    const terminateSpy = vi.fn();

    globalThis.Worker = createInProcessMockWorker(
      raw,
      (msg) => outboundMessages.push(msg),
      terminateSpy,
    ) as unknown as typeof Worker;

    const controller = new AbortController();
    const loaded = await fetchFullCatalogData(meta, descZhMap, controller.signal);

    expect(outboundMessages.map((m) => m.type)).toEqual(['ready']);
    expect(loaded.repos.length).toBe(0);
    expect(loaded.repoByNameLower.size).toBe(0);
    expect(loaded.workerClient).toBeDefined();
    expect(terminateSpy).not.toHaveBeenCalled();

    const queryFilters = { ...DEFAULT_FILTERS, q: '测序' };
    const queryRes = await loaded.workerClient!.query(queryFilters, 1, 10);
    const expectedFiltered = filterAndSortRepos(expected, queryFilters);
    expect(queryRes.totalCount).toBe(expectedFiltered.length);
    expect(queryRes.pageSlice).toEqual(expectedFiltered.slice(0, 10));

    const lookedUp = await loaded.workerClient!.lookupByNames(['ORG/BIO-REPO-0', 'org/bio-repo-12', 'missing/repo']);
    expect(lookedUp.size).toBe(2);
    expect(lookedUp.get('org/bio-repo-0')).toEqual(expected.repoByNameLower.get('org/bio-repo-0'));
    expect(lookedUp.get('org/bio-repo-12')).toEqual(expected.repoByNameLower.get('org/bio-repo-12'));

    const similar = await loaded.workerClient!.findSimilar('org/bio-repo-0', 6);
    expect(similar).toEqual(findSimilarRepos(expected, expected.repos[0], 6));

    const csvExport = await loaded.workerClient!.exportMatches(queryFilters, 'csv', 5000);
    expect(csvExport.exportedCount).toBe(expectedFiltered.length);
    expect(csvExport.totalCount).toBe(expectedFiltered.length);
    expect(csvExport.content).toBe(exportReposAsCsv(expected, expectedFiltered));

    const jsonExport = await loaded.workerClient!.exportMatches(queryFilters, 'json', 5000);
    expect(jsonExport.content).toBe(formatReposAsJson(expected, expectedFiltered));

    const analytics = await loaded.workerClient!.getAnalytics();
    expect(analytics).toEqual(resolveInsightsAnalytics(expected.meta, expected.repos));

    // Aborting after ready must still terminate the resident worker and clean up.
    controller.abort();
    expect(terminateSpy).toHaveBeenCalledTimes(1);
    await expect(loaded.workerClient!.query(DEFAULT_FILTERS, 1, 10)).rejects.toThrow();
  });

  it('matches out-of-order RPC responses strictly by requestId', async () => {
    const { meta, raw, descZhMap } = makeFixture(20);
    const terminateSpy = vi.fn();

    class OutOfOrderMockWorker {
      onmessage: ((e: MessageEvent<WorkerOutboundMessage>) => void) | null = null;
      onerror: ((e: ErrorEvent) => void) | null = null;
      onmessageerror: (() => void) | null = null;
      terminate = terminateSpy;
      private delayed: WorkerOutboundMessage | null = null;
      private handle = createCatalogWorkerHandler(
        (msg) => {
          const cloned = structuredClone(msg);
          if (cloned.type === 'queryResult' && cloned.requestId === 1) {
            this.delayed = cloned;
            return;
          }
          queueMicrotask(() => {
            this.onmessage?.({ data: cloned } as MessageEvent<WorkerOutboundMessage>);
            if (cloned.type === 'queryResult' && cloned.requestId === 2 && this.delayed) {
              const first = this.delayed;
              this.delayed = null;
              queueMicrotask(() => {
                this.onmessage?.({ data: first } as MessageEvent<WorkerOutboundMessage>);
              });
            }
          });
        },
        async () => structuredClone(raw),
      );
      postMessage(msg: WorkerInboundMessage) {
        this.handle(structuredClone(msg));
      }
    }

    globalThis.Worker = OutOfOrderMockWorker as unknown as typeof Worker;
    const loaded = await fetchFullCatalogData(meta, descZhMap);

    const p1 = loaded.workerClient!.query({ ...DEFAULT_FILTERS, q: 'bio-repo-0' }, 1, 10);
    const p2 = loaded.workerClient!.query({ ...DEFAULT_FILTERS, q: 'Bioinformatics' }, 1, 10);

    const [r1, r2] = await Promise.all([p1, p2]);
    expect(r1.totalCount).toBe(1);
    expect(r2.totalCount).toBe(18);

    loaded.workerClient!.dispose();
    expect(terminateSpy).toHaveBeenCalledTimes(1);
  });

  it('terminates the active worker and rejects with AbortError on AbortController.abort()', async () => {
    const { meta, descZhMap } = makeFixture(10);
    const terminateSpy = vi.fn();

    class HangingWorker {
      onmessage: ((e: MessageEvent<WorkerOutboundMessage>) => void) | null = null;
      onerror: ((e: ErrorEvent) => void) | null = null;
      onmessageerror: (() => void) | null = null;
      terminate = terminateSpy;
      postMessage() {}
    }

    globalThis.Worker = HangingWorker as unknown as typeof Worker;
    const controller = new AbortController();
    const promise = fetchFullCatalogData(meta, descZhMap, controller.signal);
    controller.abort();

    await expect(promise).rejects.toMatchObject({ name: 'AbortError' });
    expect(terminateSpy).toHaveBeenCalledTimes(1);
  });

  it('bypasses Worker and reads embedded JSON when data-offline-catalog is set', async () => {
    const { meta, raw, descZhMap } = makeFixture(12);
    const workerCtorSpy = vi.fn();
    globalThis.Worker = workerCtorSpy as unknown as typeof Worker;
    globalThis.fetch = vi.fn(() => {
      throw new Error('Network fetch must not run in offline mode');
    }) as unknown as typeof fetch;

    document.documentElement.setAttribute('data-offline-catalog', '');
    for (const [id, payload] of [
      ['offline-meta.json', meta],
      ['offline-repos.json', raw],
      ['offline-desc_zh.json', descZhMap],
    ] as const) {
      const node = document.createElement('script');
      node.type = 'application/json';
      node.id = id;
      node.textContent = JSON.stringify(payload);
      document.body.appendChild(node);
    }

    const { catalog } = await fetchCatalogData();
    expect(workerCtorSpy).not.toHaveBeenCalled();
    expect(catalog.workerClient).toBeUndefined();
    expect(catalog.repos.length).toBe(12);
  });

  it('hydrates topicsVocab-encoded rows identically across sync, time-sliced, and worker context paths', async () => {
    const { meta, raw, descZhMap } = makeFixture(25);
    const vocab = ['genomics', 'dna', 'bioinformatics'];
    const indexedRows = raw.rows.map((row) => {
      const copy = [...row];
      copy[13] = [0, 1];
      return copy;
    });
    const indexedRaw = { ...raw, topicsVocab: vocab, rows: indexedRows };

    const sync = hydrateCatalog(meta, indexedRaw, descZhMap);
    const sliced = await hydrateCatalogTimeSliced(meta, indexedRaw, descZhMap);

    const ctx = prepareHydrationContext(meta, indexedRaw.rows.length, descZhMap, indexedRaw.topicsVocab);
    const recordText: string[] = new Array(indexedRaw.rows.length);
    const workerRepos = indexedRaw.rows.map((r, i) => hydrateRow(ctx, r, i, recordText));

    expect(sync.repos[0].topics).toEqual(['genomics', 'dna']);
    expect('searchMetaLower' in sync.repos[0]).toBe(false);
    expect(sliced.repos).toEqual(sync.repos);
    expect(workerRepos).toEqual(sync.repos);
  });
});
