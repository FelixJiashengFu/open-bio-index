import assert from 'node:assert/strict';
import { build } from 'esbuild';
import { readFileSync } from 'node:fs';

const out = await build({
  stdin: { contents: "export * from './src/data/library'; export * from './src/hooks/useUrlFilters';", resolveDir: process.cwd() },
  platform: 'node', bundle: true, format: 'esm', write: false, define: { 'process.env.NODE_ENV': '"production"' },
});
const { STORAGE_KEY, MAX_COMPARE, toggleEntry, uniqueNames, resolveNames, parseLibrary, readRoute,
  searchParams, entryParams, compareParams, DEFAULT_FILTERS } =
  await import('data:text/javascript;base64,' + Buffer.from(out.outputFiles[0].contents).toString('base64'));
assert.equal(STORAGE_KEY, 'open-bio-index.library.v1');

const query = { ...DEFAULT_FILTERS, q: '“time series” -name:"basic demo" lang:c++', stars: '500+',
  freshness: '180d', hideArchived: false, sort: 'citations', source: 'github', lang: 'C++', license: 'MIT',
  viewMode: 'grid', pageSize: 60, page: 22, platform: 'github', domain: 'test', sub: 'one', preset: 'active90' };
const encoded = searchParams(query).toString();
assert.deepEqual(readRoute(new URLSearchParams(encoded)).filters, query);
assert.equal(searchParams(DEFAULT_FILTERS).toString(), '');
assert.deepEqual(readRoute(new URLSearchParams('sort=bad&page=-1&ps=235&stars=bad')).filters, DEFAULT_FILTERS);
assert.equal(readRoute(new URLSearchParams('tab=unknown')).tab, 'catalog');

const groups = JSON.parse(readFileSync('src/data/collections.json', 'utf8'));
for (const group of groups) {
  const names = group.items.map(item => item.name);
  const compare = compareParams(names);
  const route = readRoute(new URLSearchParams(compare.toString()));
  assert.equal(route.tab, 'compare');
  assert.equal(route.picked.length, Math.min(names.length, MAX_COMPARE));
  assert.deepEqual(route.picked, names.slice(0, MAX_COMPARE).map(n => n.toLowerCase()));
}
assert.deepEqual(readRoute(new URLSearchParams('pick=A&pick=a&pick=b&pick=c&pick=d&pick=e')).picked, ['a','b','c','d']);
assert.deepEqual(uniqueNames([null, 3, 'Example', '', 'example']), ['example']);
const records = new Map([['name', { id: 124 }], ['test', { id: 1 }]]);
assert.deepEqual(resolveNames(['Test', 'Gone', 'NAME'], records).map(r => r.id), [1,124]);

let saved = parseLibrary(null);
saved = toggleEntry(saved, 'names', 'example');
saved = toggleEntry(saved, 'searches', encoded);
saved.notes.example = 'private text';
assert.deepEqual(parseLibrary(JSON.stringify(saved)), saved);
assert.deepEqual(toggleEntry(saved, 'names', 'example').notes, {});
assert.deepEqual(toggleEntry(saved, 'searches', encoded).searches, []);
assert.deepEqual(parseLibrary('{"names":[null,3],"searches":[1],"notes":{"other":"x"}}'), parseLibrary(null));
assert.throws(() => parseLibrary('{'));
globalThis.window = { location: { protocol: 'file:', hash: '#?' + encoded, search: '' } };
assert.deepEqual(readRoute(entryParams()).filters, query);
console.log('PASS: URL round trips, offline links, comparison, saved searches and private notes.');
