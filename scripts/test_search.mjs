// Run from the repository root after npm ci: node scripts/test_search.mjs
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { build } from 'esbuild';

const bundle = await build({
  stdin: {
    contents: [
      "export * from './src/data/loadCatalog.ts'",
      "export * from './src/data/searchEngine.ts'",
      "export * from './src/data/searchQuery.ts'",
    ].join('\n'),
    resolveDir: process.cwd(),
  },
  bundle: true,
  format: 'esm',
  write: false,
});
const { hydrateCatalog, DEFAULT_FILTERS, filterAndSortRepos, findSimilarRepos, highlightTerms, exportReposAsCsv } =
  await import('data:text/javascript;base64,' + Buffer.from(bundle.outputFiles[0].contents).toString('base64'));
const read = name => JSON.parse(readFileSync('public/data/' + name + '.json', 'utf8'));
const search = (catalog, q, patch = {}) => filterAndSortRepos(catalog, { ...DEFAULT_FILTERS, q, ...patch });
const ids = records => records.map(r => r.id).sort((a, b) => a - b);

const mini = hydrateCatalog({
  domains: [
    { id: 'graphics', name_en: 'Visual tools', name_zh: '可视化', subcategories: [] },
    { id: 'stats', name_en: 'Statistics', name_zh: '统计', subcategories: [] },
  ],
  languages: [{ name: 'Python' }, { name: 'C++' }],
  licenses: [{ name: 'Unspecified' }, { name: 'MIT' }, { name: 'NOASSERTION' }],
  sources: ['topic', 'seed'],
  platforms: [{ id: 'github' }, { id: 'zenodo' }],
}, { rows: [
  // Full name, description, stars, forks, language, license, age, created, flags, domain, mask, subdomains, sources, topics ...
  ['a/chart', 'Draw bird maps', 10, 0, 0, 1, 20, '', 0, 0, 1, [1], 3, ['plots', 'maps'], 'https://example.com/', 'v1', 0, 95, 0, '', 'pip install chart'],
  ['b/bird', 'maps for beginners', 9, 0, 1, 0, 70, '', 0, 0, 1, [1], 1, ['plots', 'maps-lite'], '', '', 0, 70],
  ['zenodo:chart book', 'bird sightings and maps', 8, 0, 1, 2, 10, '', 32, 0, 1, [1], 2, ['bird', 'maps'], '', 'Unknown', 0, 60, 1, 'https://example.com/book'],
  ['c/legacy', 'Draw bird maps', 7, 0, 0, 1, 100, '', 1, 0, 1, [1], 2, ['plots', 'maps'], '', 'v1', 0, 40],
  ['d/numbers', '', 6, 0, 0, 1, 9999, '', 0, 1, 2, [], 1, [], '', '', 0, 35],
  ['e/overlay', 'Overlay on a map', 5, 0, 0, 0, 100, '', 0, 0, 1, [1], 1, ['plots', 'maps'], '', '', 0, 30],
] }, { 'b/bird': '观察鸟类分布' });
function check(q, expected, patch) {
  assert.deepEqual(ids(search(mini, q, patch)), expected, q + ' ' + JSON.stringify(patch));
}
check('"bird maps"', [0]); // do not match adjacent fields or distinct tags
check('“BIRD MAPS”', [0]);
check('"bird maps', [0]);
check('bird -"bird maps"', [1, 2]);
check('bird -name:bird', [0, 2]);
check('bird -maps', []);
check('"观察鸟类"', [1]);
check('"visual tools"', []); // labels are not literal text
check('name:"chart book"', [2]);
check('zenodo:chart', [2]); // a registry prefix stays searchable
check('name:"bird maps"', []);
check('topic:MAPS topic:plots', [0, 5]);
check('topic:maps -topic:plots', [2]);
check('topic:map', []);
check('has:license', [0, 4]);
check('has:release has:install has:homepage', [0]);
check('-has:release', [1, 2, 4, 5]);
check('has:zh', [1]);
check('-has:topics', [4]);
check('has:license -has:license', []);
check('source:seed -platform:github', [2]);
check('source:missing', []);
check('domain:missing', []);
check('platform:missing', []);
check('name:bird', [], { source: 'missing' });
check('dom:"visual tools" language:cpp -name:book', [1]);
check('plat:github stars:>6 star:<=10 lic:mit -archived', [0], { hideArchived: false });
check('is:unarchived -license:mit -lang:cpp', [5], { hideArchived: false });
check('has:release has:license', [0, 3], { hideArchived: false });
check('has:topics', [0], { freshness: '30d', platform: 'github' });
assert.deepEqual(highlightTerms('-name:foo -"bar baz" topic:maps name:"chart book" has:license'), ['chart book', 'maps']);
assert.deepEqual(findSimilarRepos(mini, mini.repos[0], 1).map(r => r.id), [5]);
assert.deepEqual(ids(findSimilarRepos(mini, mini.repos[0])), [1, 2, 5]);
assert.deepEqual(findSimilarRepos(mini, mini.repos[0], 0), []);

// The compact catalog reuses one numeric slot. A spreadsheet must not add
// citation counts and Hugging Face likes to the number of repository stars.
const metrics = ['stars', 'citations', 'likes'];
const csvRecords = metrics.map((metric, stars) => ({ ...mini.repos[0], metric, stars }));
const [header, ...csvRows] = exportReposAsCsv(mini, csvRecords).split('\r\n');
const columns = header.split(',');
assert.equal(columns.indexOf('stars'), 3);
for (const [index, row] of csvRows.entries()) {
  const cells = row.split(','); // these fixture values have no embedded commas
  assert.equal(cells.length, columns.length);
  assert.equal(cells[columns.indexOf('metric')], metrics[index]);
  for (const metric of metrics) {
    assert.equal(cells[columns.indexOf(metric)], metric === metrics[index] ? String(index) : '');
  }
}

const raw = read('repos');
const catalog = hydrateCatalog(read('meta'), raw, read('desc_zh'));
const rows = catalog.repos;
const active = rows.filter(r => !r.isArchived);
for (const [platformId, metric] of [['journals', 'citations'], ['huggingface', 'likes'], ['github', 'stars']]) {
  const subset = active.filter(r => r.platformId === platformId);
  assert.ok(subset.length && subset.every(r => r.metric === metric), platformId);
}
assert.equal(search(catalog, '', { sort: 'citations' })[0].metric, 'citations');
assert.ok(search(catalog, 'stars:>0').every(r => r.metric !== 'citations'));
function compare(q, expected, patch) {
  const hits = search(catalog, q, patch);
  assert.ok(expected.length > 0, 'Missing expected examples: ' + q);
  assert.deepEqual(ids(hits), ids(expected), q);
  console.log(q + ' → ' + hits.length.toLocaleString() + ' matches');
}
compare('topic:visualization has:license', active.filter(r => r.topics.includes('visualization') && !!r.license));
compare('source:seed', active.filter(r => (r.srcMask & (1 << catalog.sourceIdxById.seed)) !== 0));
compare('lang:js -lang:java', active.filter(r => r.langLower === 'javascript'));
compare('has:zh', active.filter(r => !!catalog.descZhMap[r.fullNameLower]));
compare('has:release -platform:github', active.filter(r => !!r.releaseTag && r.platformId !== 'github'));
compare('"data visualization"', active.filter(r =>
  [r.fullNameLower, r.descLower, ...r.topics, catalog.descZhMap[r.fullNameLower] || '']
    .some(value => value.toLowerCase().includes('data visualization'))));
compare('stars:>10 stars:<200 license:mit', active.filter(r =>
  r.metric !== 'citations' && r.stars > 10 && r.stars < 200 && r.licenseLower.includes('mit')));

// The broad path scans joined chunks. The selective path inspects only candidate
// slices. Both must have the same text semantics, including exclusions and 生态学.
for (const q of ['plot', '生态学', 'plot -awesome']) {
  // Run the selective query first. Caching its partial bitmap as a full hit
  // could hide records on the next query after the topic filter is removed.
  const scoped = search(catalog, q + ' topic:visualization');
  const expected = search(catalog, q).filter(r => r.topics.includes('visualization'));
  assert.deepEqual(ids(scoped), ids(expected), q);
  compare(q + ' topic:visualization', expected);
}
const preview = hydrateCatalog(catalog.meta, { ...raw, rows: raw.rows.slice(0, 120) }, catalog.descZhMap);
const previewHits = search(preview, 'python');
const fullHits = search(catalog, 'python');
assert.ok(fullHits.length > 120 && previewHits.length <= 120);
assert.deepEqual(ids(previewHits), ids(fullHits.filter(r => r.id < 120)));
const dated = search(catalog, 'topic:visualization', { sort: 'created' });
assert.ok(dated.every((r, i) => !i || r.createdDate <= dated[i - 1].createdDate));
const first = rows.find(r => !r.isArchived && r.topics.includes('visualization'));
const related = findSimilarRepos(catalog, first);
assert.ok(related.length > 0 && related.length <= 6);
assert.ok(related.every(r => !r.isArchived && r !== first && r.fullNameLower !== first.fullNameLower));
assert.deepEqual(ids(related), ids(findSimilarRepos(catalog, first, 6)));
assert.ok(rows.every((r, i) => r.id === i), 'search must not reorder the original catalog');
console.log('PASS  Literal phrases, scoped filters, negation, recommendation ranking and ' + rows.length.toLocaleString() + ' real records.');
