// Run after npm run build. Exercise the shipped preview and the real async loader
// without network timing assumptions or another framework.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { setImmediate } from 'node:timers/promises';
import { build } from 'esbuild';

const read = name => JSON.parse(readFileSync('dist/data/' + name + '.json', 'utf8'));
const preview = read('repos_top');
const meta = read('meta');
const raw = read('repos');
const zh = read('desc_zh');
assert.equal(preview.generated_at, meta.generated_at);
assert.equal(preview.v, meta.v);
assert.deepEqual(preview.fields, raw.fields);
assert.equal(preview.topicsVocab, undefined);
const decodeRow = row => {
  if (!Array.isArray(raw.topicsVocab)) return row;
  const copy = [...row];
  copy[13] = (row[13] || []).map(i => (typeof i === 'number' ? raw.topicsVocab[i] : i));
  return copy;
};
assert.deepEqual(preview.rows, raw.rows.filter(row => !(row[8] & 1)).slice(0, 200).map(decodeRow));
const names = new Set(preview.rows.map(row => row[0].toLowerCase()));
assert.deepEqual(preview.descZhMap, Object.fromEntries(Object.entries(zh).filter(([name]) => names.has(name))));

const bundle = await build({
  entryPoints: ['src/data/loadCatalog.ts'], bundle: true, write: false, format: 'esm',
});
const { fetchCatalogData } = await import('data:text/javascript;base64,' +
  Buffer.from(bundle.outputFiles[0].contents).toString('base64'));

// Keep one extra row in the "full" fixture to detect an accidental partial result.
raw.rows = raw.rows.slice(0, 201);
meta.total_repos = raw.rows.length;
const originalFetch = globalThis.fetch;
function start({ prefix = preview, all = raw, enabled = true } = {}) {
  const requests = [];
  const shown = [];
  const controller = new AbortController();
  globalThis.fetch = async (url, { signal }) => {
    assert.equal(signal, controller.signal);
    requests.push(url);
    const data = {
      './data/meta.json': meta,
      './data/repos_top.json': prefix,
      './data/repos.json': all,
      './data/desc_zh.json': zh,
    }[url];
    if (!data) return { ok: false, status: 404 };
    return { ok: true, json: () => data };
  };
  const result = fetchCatalogData(controller.signal, enabled ? cat => shown.push(cat.repos.length) : undefined);
  return { requests, shown, controller, result };
}

try {
  const full = Promise.withResolvers();
  const first = start({ all: full.promise });
  await setImmediate();
  assert.deepEqual(first.shown, [200]);
  assert.ok(first.requests.includes('./data/repos.json'));
  full.resolve(raw);
  assert.equal((await first.result).catalog.repos.length, 201);

  const deepLink = start({ enabled: false });
  await deepLink.result;
  assert.ok(!deepLink.requests.includes('./data/repos_top.json'));

  for (const prefix of [null, { ...preview, generated_at: 'stale' }, { ...preview, rows: [null] }]) {
    const fallback = start({ prefix });
    assert.equal((await fallback.result).catalog.repos.length, 201);
    assert.deepEqual(fallback.shown, []);
  }

  const late = Promise.withResolvers();
  const fast = start({ prefix: late.promise });
  assert.equal((await fast.result).catalog.repos.length, 201);
  late.resolve(preview);
  await setImmediate();
  assert.deepEqual(fast.shown, []);

  const cancelled = start();
  cancelled.controller.abort();
  await assert.rejects(cancelled.result, { name: 'AbortError' });
  assert.deepEqual(cancelled.shown, []);

  const partial = start({ all: preview });
  await assert.rejects(partial.result, /do not match/);
  assert.equal((await start().result).catalog.repos.length, 201);
  console.log('Catalog preview, fallback, race, cancellation, full load and retry checks passed.');
} finally {
  globalThis.fetch = originalFetch;
}
