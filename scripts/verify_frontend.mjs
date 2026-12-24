import fs from 'node:fs';
import path from 'node:path';
import { performance } from 'node:perf_hooks';
import { pathToFileURL } from 'node:url';

const root = process.cwd();

async function importTsModule(relPath) {
  const absPath = path.join(root, relPath);
  try {
    return await import(pathToFileURL(absPath).href);
  } catch {
    // Fallback bundling relative TypeScript imports via esbuild
    const { build } = await import('esbuild');
    const res = await build({
      entryPoints: [absPath],
      bundle: true,
      write: false,
      format: 'esm',
      platform: 'neutral',
      mainFields: ['module', 'main'],
    });
    const code = res.outputFiles[0].text;
    const dataUrl = `data:text/javascript;base64,${Buffer.from(code, 'utf8').toString('base64')}`;
    return await import(dataUrl);
  }
}

const { fetchInitialCatalogData, hydrateCatalog } = await importTsModule('src/data/loadCatalog.ts');
const { DEFAULT_FILTERS, filterAndSortRepos } = await importTsModule('src/data/searchEngine.ts');
const { getBilingualDescription } = await importTsModule('src/data/bilingualDesc.ts');
const { safeGitCloneUrl, safeHttpUrl, safeInstallCmd } = await importTsModule('src/data/safeUrl.ts');

const metaPath = path.join(root, 'public/data/meta.json');
const reposPath = path.join(root, 'public/data/repos.json');
const reposTopPath = path.join(root, 'public/data/repos_top.json');
const descZhPath = path.join(root, 'public/data/desc_zh.json');

if (!fs.existsSync(metaPath) || !fs.existsSync(reposPath) || !fs.existsSync(reposTopPath) || !fs.existsSync(descZhPath)) {
  console.error('FAIL: public/data/meta.json, repos.json, repos_top.json, or desc_zh.json is missing.');
  process.exit(1);
}

const meta = JSON.parse(fs.readFileSync(metaPath, 'utf8'));
const raw = JSON.parse(fs.readFileSync(reposPath, 'utf8'));
const rawTopText = fs.readFileSync(reposTopPath, 'utf8');
const descZhMap = JSON.parse(fs.readFileSync(descZhPath, 'utf8'));

const failures = [];
const latencies = [];

function fail(msg) {
  failures.push(msg);
  console.error(`FAIL: ${msg}`);
}

// 0a. Backward-compatibility check: 18-column v1 row without meta.platforms
{
  const v1Meta = { ...meta };
  delete v1Meta.platforms;
  const v1Row = Array.isArray(raw.rows[0]) ? (raw.rows.find((row) => Number(row[18] || 0) === 0) || raw.rows[0]).slice(0, 18) : ['org/demo', 'desc', 10, 1, 0, 0, 5, '2025-01-01', 0, 0, 1, [], 1, [], '', '', 0, 50];
  const v1Cat = hydrateCatalog(v1Meta, { v: 1, fields: [], rows: [v1Row] });
  const r0 = v1Cat.repos[0];
  if (!r0 || r0.platformId !== 'github' || r0.isNonGithub !== false || !r0.url.startsWith('https://github.com/')) {
    fail('v1 18-column backward compatibility hydration failed');
  }
}

// 0b. Hydrate Stage 1 shard (repos_top.json) and measure parse + hydration latency
const tStage1Start = performance.now();
const rawTop = JSON.parse(rawTopText);
const stage1Catalog = hydrateCatalog(meta, rawTop, descZhMap);
const stage1Ms = performance.now() - tStage1Start;
console.log(
  `Hydrated Stage 1 shard (repos_top.json): ${stage1Catalog.repos.length} rows in ${stage1Ms.toFixed(2)} ms (limit < 50ms)`
);
if (stage1Catalog.repos.length !== 200) {
  fail(`Expected 200 rows in repos_top.json, got ${stage1Catalog.repos.length}`);
}
if (stage1Ms >= 50) {
  fail(`Stage 1 parse + hydration latency >= 50ms: ${stage1Ms.toFixed(2)} ms`);
}

// 0c. Hydrate real v2 catalog with curated desc_zh.json
const tHydrate0 = performance.now();
const catalog = hydrateCatalog(meta, raw, descZhMap);
const hydrateMs = performance.now() - tHydrate0;

// 0d. Verify exact row parity between Stage 1 page 1 and full-catalog page 1 under DEFAULT_FILTERS
{
  const stage1DefaultHits = filterAndSortRepos(stage1Catalog, DEFAULT_FILTERS);
  const fullDefaultHits = filterAndSortRepos(catalog, DEFAULT_FILTERS);
  for (const pageSize of [30, 60, 100]) {
    const s1Slice = stage1DefaultHits.slice(0, pageSize);
    const fullSlice = fullDefaultHits.slice(0, pageSize);
    if (s1Slice.length !== pageSize || fullSlice.length !== pageSize) {
      fail(`Unexpected page 1 length for pageSize=${pageSize}: stage1=${s1Slice.length}, full=${fullSlice.length}`);
    } else {
      const mismatchIdx = s1Slice.findIndex(
        (r, idx) =>
          r.fullNameLower !== fullSlice[idx].fullNameLower ||
          r.stars !== fullSlice[idx].stars ||
          r.quality !== fullSlice[idx].quality ||
          r.platformId !== fullSlice[idx].platformId
      );
      if (mismatchIdx !== -1) {
        fail(
          `Stage 1 vs full-catalog page 1 mismatch at index ${mismatchIdx} (pageSize=${pageSize}): ` +
            `${s1Slice[mismatchIdx].fullName} != ${fullSlice[mismatchIdx].fullName}`
        );
      }
    }
  }
  console.log('  [stage1-parity] Stage 1 page 1 matches full-catalog page 1 exactly for pageSize 30/60/100');
}

// 0e. Regression test: Stage 1 loader must NOT fetch repos.json, and must fall back cleanly on 404
{
  const origFetch = globalThis.fetch;
  const requestedUrls = [];
  const makeJsonResp = (obj) => ({ ok: true, status: 200, json: async () => obj });
  try {
    globalThis.fetch = async (url) => {
      const s = String(url);
      requestedUrls.push(s);
      if (s.endsWith('meta.json')) return makeJsonResp(meta);
      if (s.endsWith('repos_top.json')) return makeJsonResp(rawTop);
      if (s.endsWith('weekly_changelog.json')) return { ok: false, status: 404, json: async () => null };
      if (s.endsWith('desc_zh.json')) return makeJsonResp(descZhMap);
      if (s.endsWith('repos.json')) {
        throw new Error('Stage 1 must not request full repos.json when repos_top.json is available');
      }
      return { ok: false, status: 404, json: async () => null };
    };
    const stage1Result = await fetchInitialCatalogData();
    if (!stage1Result.isPartial || stage1Result.catalog.repos.length !== 200) {
      fail(`Expected Stage 1 isPartial=true with 200 rows, got isPartial=${stage1Result.isPartial}, rows=${stage1Result.catalog.repos.length}`);
    }
    if (requestedUrls.some((u) => u.endsWith('repos.json'))) {
      fail('Stage 1 fetchInitialCatalogData requested repos.json despite repos_top.json being available');
    }

    const fallbackUrls = [];
    const miniFull = { v: raw.v, fields: raw.fields, rows: raw.rows.slice(0, 50) };
    globalThis.fetch = async (url) => {
      const s = String(url);
      fallbackUrls.push(s);
      if (s.endsWith('meta.json')) return makeJsonResp(meta);
      if (s.endsWith('repos_top.json')) return { ok: false, status: 404, json: async () => null };
      if (s.endsWith('weekly_changelog.json')) return { ok: false, status: 404, json: async () => null };
      if (s.endsWith('desc_zh.json')) return makeJsonResp(descZhMap);
      if (s.endsWith('repos.json')) return makeJsonResp(miniFull);
      return { ok: false, status: 404, json: async () => null };
    };
    const fallbackResult = await fetchInitialCatalogData();
    if (fallbackResult.isPartial || fallbackResult.catalog.repos.length !== 50 || !fallbackUrls.some((u) => u.endsWith('repos.json'))) {
      fail('Stage 1 404 fallback to repos.json failed');
    }
    console.log('  [stage1-loader] Stage 1 avoids repos.json and falls back cleanly on 404');
  } finally {
    globalThis.fetch = origFetch;
  }
}

const populatedPlatforms = catalog.platforms.filter((p) => p.count > 0);
console.log(
  `Hydrated v${raw.v || 1} catalog: ${catalog.repos.length.toLocaleString()} entries (${populatedPlatforms.length}/${catalog.platforms.length} populated platforms, ${meta.domains.length} domains, ${catalog.subcategories.length} subcategories) in ${hydrateMs.toFixed(2)} ms`
);

// Shared CI runners pause for garbage collection or a noisy neighbour now and then, which once pushed a
// 40 ms query to 87 ms. Each query is therefore timed three times and judged by its median run.
function timeMedian(fn) {
  const runs = [];
  let result;
  for (let k = 0; k < 3; k++) {
    const t0 = performance.now();
    result = fn();
    runs.push(performance.now() - t0);
  }
  runs.sort((a, b) => a - b);
  return { result, dt: runs[1] };
}

function runQuery(label, patch) {
  const filters = { ...DEFAULT_FILTERS, ...patch };
  const { result: hits, dt } = timeMedian(() => filterAndSortRepos(catalog, filters));
  latencies.push({ label, dt, count: hits.length });
  console.log(`  [${label}] ${hits.length.toLocaleString()} hits in ${dt.toFixed(2)} ms`);
  if (dt >= 60) {
    fail(`Search latency >= 60ms for [${label}]: ${dt.toFixed(2)} ms`);
  }
  return { hits, dt };
}

// 1. Catalog & v2 hydration integrity
if (catalog.repos.length === 0) {
  fail('Catalog has 0 repositories');
}
if (!Array.isArray(meta.platforms) || meta.platforms.length < 10) {
  fail(`Expected >= 10 platforms in meta.platforms, found ${meta.platforms?.length ?? 0}`);
}
if (populatedPlatforms.length < 10) {
  fail(`Expected >= 10 populated platforms, found ${populatedPlatforms.length}`);
}
const missingMeta = catalog.repos.filter((r) => !r.searchMetaLower || r.searchMetaLower.trim().length === 0).length;
if (missingMeta > 0) {
  fail(`${missingMeta} entries are missing pre-lowercased searchMetaLower`);
}
const missingUrl = catalog.repos.filter((r) => !r.url || !r.url.startsWith('http')).length;
if (missingUrl > 0) {
  fail(`${missingUrl} entries are missing valid http(s) url after hydration`);
}

// 2. Exact-name flagship lookups across domains
for (const [q, slug] of [
  ['minimap2', 'lh3/minimap2'],
  ['scanpy', 'scverse/scanpy'],
  ['biopython', 'biopython/biopython'],
  ['cellpose', 'mouseland/cellpose'],
  ['snakemake', 'snakemake/snakemake'],
]) {
  const { hits } = runQuery(`q="${q}"`, { q });
  if (!hits.slice(0, 10).some((r) => r.fullNameLower === slug)) {
    fail(`Searching "${q}" did not return ${slug} in the top 10`);
  }
}

// 3. Multi-term query must return a flagship
const { hits: scPyHits } = runQuery('q="single-cell python"', { q: 'single-cell python' });
if (!scPyHits.some((r) => r.fullNameLower === 'scverse/scanpy' || r.fullNameLower === 'scverse/scvi-tools')) {
  fail('Searching "single-cell python" did not return scanpy or scvi-tools');
}

// 4. Bilingual Chinese search "单细胞" must return single-cell flagships
const { hits: scZhHits } = runQuery('q="单细胞"', { q: '单细胞' });
if (scZhHits.length === 0 || !scZhHits.some((r) => r.fullNameLower === 'scverse/scanpy' || r.fullNameLower === 'satijalab/seurat')) {
  fail('Searching "单细胞" did not include scanpy or seurat');
}

// 5. Additional bilingual & abbreviation queries
for (const term of ['宏基因组', '系统发育', '蛋白质结构', 'rna-seq', '神经影像']) {
  const { hits } = runQuery(`q="${term}"`, { q: term });
  if (hits.length === 0) {
    fail(`Bilingual/domain search "${term}" returned 0 repos`);
  }
}

// 6. Multi-platform benchmarks: GitLab, Bioconductor, bio.tools, workflows, academic codes, Zenodo, Hugging Face
const nonGhChecks = [
  ['busco', (r) => r.platformId === 'gitlab' && r.fullNameLower.includes('busco')],
  ['DESeq2', (r) => r.platformId === 'bioconductor'],
  ['blast', (r) => r.fullNameLower.includes('blast')],
  ['bioconductor', (r) => r.platformId === 'bioconductor'],
  ['nf-core', (r) => r.platformId === 'workflows'],
  ['zenodo', (r) => r.platformId === 'zenodo'],
  ['huggingface', (r) => r.platformId === 'huggingface'],
];
for (const [q, pred] of nonGhChecks) {
  const { hits } = runQuery(`q="${q}"`, { q });
  if (!hits.some(pred)) {
    fail(`Searching "${q}" did not return the expected non-GitHub entry`);
  }
}

// 7. Quick Presets: Niche Gems & Beyond GitHub
const { hits: nicheHits } = runQuery('preset="niche"', { preset: 'niche' });
if (nicheHits.length === 0 || nicheHits.some((r) => r.stars >= 60 || r.isArchived)) {
  fail('Niche Gems preset returned no entries or leaked >=60★ / archived entries');
}

const { hits: beyondHits } = runQuery('preset="beyond-github"', { preset: 'beyond-github' });
if (beyondHits.length === 0) {
  fail('Beyond GitHub preset returned 0 entries');
}
const nonGhPlatformsInHits = new Set(beyondHits.map((r) => r.platformId));
if (beyondHits.some((r) => !r.isNonGithub || r.platformId === 'github')) {
  fail('Beyond GitHub preset leaked GitHub entries');
}
if (nonGhPlatformsInHits.size < 8) {
  fail(`Expected >= 8 non-GitHub platforms in beyond-github preset, got ${nonGhPlatformsInHits.size}`);
}
console.log(`  [beyond-github platforms] ${nonGhPlatformsInHits.size} non-GitHub platforms active`);

// 8. Platform facet filter
const { hits: platGitlabHits } = runQuery('platform="gitlab"', { platform: 'gitlab' });
if (platGitlabHits.length === 0 || platGitlabHits.some((r) => r.platformId !== 'gitlab')) {
  fail('Platform filter "gitlab" failed');
}

// 9. All 14 domains must have matches
if (meta.domains.length !== 14) {
  fail(`Expected 14 domains in meta.json, found ${meta.domains.length}`);
}
let minDomainHits = Infinity;
let minDomainId = '';
for (const dom of meta.domains) {
  const { result: hits, dt } = timeMedian(() => filterAndSortRepos(catalog, { ...DEFAULT_FILTERS, domain: dom.id }));
  latencies.push({ label: `domain=${dom.id}`, dt, count: hits.length });
  if (hits.length === 0) {
    fail(`Domain "${dom.id}" (${dom.name_en}) has 0 active matches`);
  }
  if (dt >= 60) {
    fail(`Domain filter latency >= 60ms for ${dom.id}: ${dt.toFixed(2)} ms`);
  }
  if (hits.length < minDomainHits) {
    minDomainHits = hits.length;
    minDomainId = dom.id;
  }
}
console.log(
  `  [all 14 domains] populated (smallest active domain: ${minDomainId} = ${minDomainHits.toLocaleString()} entries)`
);

const maxLatency = Math.max(...latencies.map((l) => l.dt));
const avgLatency = latencies.reduce((acc, l) => acc + l.dt, 0) / latencies.length;

console.log(
  `Latency summary across ${latencies.length} real queries: avg=${avgLatency.toFixed(2)} ms, max=${maxLatency.toFixed(2)} ms (limit < 60ms)`
);

// 7. Bilingual description engine check (curated + synthesized long-tail)
for (const slug of ['scverse/scanpy', 'nextflow-io/nextflow', 'gitlab:ezlab/busco', 'academic:blast+']) {
  const rec = catalog.repos.find((r) => r.fullNameLower === slug);
  if (!rec) {
    fail(`Missing bilingual check repo: ${slug}`);
  } else {
    const bi = getBilingualDescription(rec, catalog, catalog.descZhMap);
    if (!/[\u4e00-\u9fff]/.test(bi.zh) || !bi.en) {
      fail(`Bilingual description invalid for ${slug}: zh=${bi.zh}`);
    }
  }
}
const uncurated = catalog.repos.find((r) => !descZhMap[r.fullNameLower] && r.desc.length > 10);
if (!uncurated) {
  fail('Could not find uncurated long-tail repo for bilingual synthesis test');
} else {
  const biLong = getBilingualDescription(uncurated, catalog, catalog.descZhMap);
  if (!/[\u4e00-\u9fff]/.test(biLong.zh)) {
    fail(`Synthesized Chinese description failed for ${uncurated.fullName}`);
  }
  console.log(`  [bilingual sample] ${uncurated.fullName} -> ${biLong.zh}`);
}

// 10. Structured search operators & bilingual synonym expansion
const { hits: opLangStarsHits } = runQuery('q="lang:python stars:>500"', { q: 'lang:python stars:>500' });
if (
  opLangStarsHits.length === 0 ||
  opLangStarsHits.some((r) => r.langLower !== 'python' || r.stars <= 500)
) {
  fail('Operator query lang:python stars:>500 returned invalid records');
}

const { hits: opLicHits } = runQuery('q="license:mit"', { q: 'license:mit' });
if (opLicHits.length === 0 || opLicHits.some((r) => !r.licenseLower.includes('mit'))) {
  fail('Operator query license:mit returned invalid records');
}

const { hits: opNegHits } = runQuery('q="samtools -awesome -archived"', {
  q: 'samtools -awesome -archived',
  hideArchived: false,
});
if (opNegHits.length === 0 || opNegHits.some((r) => r.isArchived || r.fullNameLower.includes('awesome'))) {
  fail('Negation operator -awesome -archived leaked excluded entries');
}

const { hits: opPlatHits } = runQuery('q="platform:gitlab busco"', { q: 'platform:gitlab busco' });
if (!opPlatHits.some((r) => r.platformId === 'gitlab')) {
  fail('Operator query platform:gitlab busco missed GitLab entries');
}

for (const zhQ of ['单细胞', '宏基因组', '冷冻电镜', '基因编辑']) {
  const { hits: synHits } = runQuery(`zh-synonym="${zhQ}"`, { q: zhQ });
  if (synHits.length === 0) {
    fail(`Bilingual synonym query "${zhQ}" returned 0 hits`);
  }
}

// 10b. Metadata-first prefiltering: zero metadata candidates must perform zero searchText chunk scans,
//      and narrowed filtered+negated queries must match the unfiltered scan filtered by metadata.
{
  let chunkTextReads = 0;
  const guardedCatalog = {
    ...catalog,
    searchText: catalog.searchText.map((c) => ({
      ids: c.ids,
      starts: c.starts,
      wide: c.wide,
      get text() {
        chunkTextReads++;
        return c.text;
      },
    })),
  };
  const emptyCombo = filterAndSortRepos(guardedCatalog, {
    ...DEFAULT_FILTERS,
    preset: 'niche',
    stars: '500+',
    q: 'genome assembly pipeline -awesome',
  });
  if (emptyCombo.length !== 0 || chunkTextReads !== 0) {
    fail(`Zero-candidate metadata query performed ${chunkTextReads} chunk text scan(s) (expected 0)`);
  }
  const lang5 = meta.languages[5]?.name || 'HTML';
  const filteredIds = filterAndSortRepos(catalog, {
    ...DEFAULT_FILTERS,
    lang: lang5,
    q: 'genome assembly -awesome',
  }).map((r) => r.id);
  const unfilteredIds = filterAndSortRepos(catalog, {
    ...DEFAULT_FILTERS,
    q: 'genome assembly -awesome',
  })
    .filter((r) => r.langLower === lang5.toLowerCase())
    .map((r) => r.id);
  if (
    filteredIds.length !== unfilteredIds.length ||
    filteredIds.some((id, idx) => id !== unfilteredIds[idx])
  ) {
    fail(`Metadata-first filtered search diverged from unfiltered scan (${filteredIds.length} vs ${unfilteredIds.length})`);
  } else {
    console.log(`  [metadata-first prefilter] 0 scans on empty metadata; exact match (${filteredIds.length} hits for lang=${lang5})`);
  }
}

// 11. safeHttpUrl hardening edge cases
const safeOk = safeHttpUrl('https://bioconductor.org/packages/') === 'https://bioconductor.org/packages/';
const safeLocal = safeHttpUrl('http://localhost:3000/app') === 'http://localhost:3000/app';
const safeBadJs = safeHttpUrl('javascript:alert(1)') === '';
const safeBadProtoRel = safeHttpUrl('//evil.example.com') === '';
const safeBadAuth = safeHttpUrl('https://user:pass@example.com') === '';
const safeBadNoDot = safeHttpUrl('https://invalidhost/path') === '';
const safeBadSpace = safeHttpUrl('http://bad url.com') === '';
const safeBadTag = safeHttpUrl('<script>alert(1)</script>') === '';
const safeSiciDoi = safeHttpUrl('https://doi.org/10.1002/(sici)1096-987x(199803)19:4<377::aid-jcc1>3.0.co;2-p').startsWith('https://doi.org/10.1002/');
if (!safeOk || !safeLocal || !safeBadJs || !safeBadProtoRel || !safeBadAuth || !safeBadNoDot || !safeBadSpace || !safeBadTag || !safeSiciDoi) {
  fail('safeHttpUrl security/sanitization edge check failed');
}

// 12. safeInstallCmd, safeGitCloneUrl, hydrateCatalog, and RepoDrawer command injection checks
{
  const poisonedCmds = [
    'pip install demo-pkg\necho INERT_MARKER_NEWLINE',
    'pip install demo-pkg\recho INERT_MARKER_CR',
    'pip install demo-pkg; echo INERT_MARKER_SEMI',
    'pip install demo-pkg && echo INERT_MARKER_AND',
    'pip install demo-pkg | cat',
    'pip install `whoami`',
    'pip install $(id)',
    'pip install demo-pkg > /tmp/out',
    'pip install demo-pkg < /etc/passwd',
    'pip install demo-pkg\\necho evil',
    'git clone https://gitlab.example.org/org/repo.git;echo_INERT_MARKER_SEMI',
    'julia -e \'using Pkg; Pkg.add("Molly"); run(`id`)\'',
    'bash -c "echo evil"',
  ];
  for (const bad of poisonedCmds) {
    if (safeInstallCmd(bad) !== '') {
      fail(`safeInstallCmd accepted poisoned input: ${JSON.stringify(bad)}`);
    }
  }
  const safeCmds = [
    'pip install pysam',
    'conda install -c bioconda samtools',
    'install.packages("quanteda")',
    'BiocManager::install("DESeq2")',
    'git clone https://gitlab.cern.ch/lhcb/Moore.git',
    'julia -e \'using Pkg; Pkg.add("Molly")\'',
    'DOI: 10.1021/acs.jcim.3c00100',
  ];
  for (const good of safeCmds) {
    if (safeInstallCmd(good) !== good) {
      fail(`safeInstallCmd rejected legitimate input: ${JSON.stringify(good)}`);
    }
  }

  const badCloneUrls = [
    'https://gitlab.example.org/biolab/seq-tool;echo_INERT_MARKER_URL',
    'https://gitlab.example.org/biolab/seq-tool&id',
    'https://gitlab.example.org/biolab/seq-tool|sh',
    'https://gitlab.example.org/biolab/$(id)',
    'https://gitlab.example.org/biolab/`id`',
    'https://gitlab.example.org/biolab/repo "extra"',
    'http://gitlab.example.org/biolab/seq-tool',
  ];
  for (const badUrl of badCloneUrls) {
    if (safeGitCloneUrl(badUrl) !== '') {
      fail(`safeGitCloneUrl accepted unsafe URL: ${JSON.stringify(badUrl)}`);
    }
  }
  if (safeGitCloneUrl('https://gitlab.cern.ch/lhcb/Moore/') !== 'https://gitlab.cern.ch/lhcb/Moore.git') {
    fail('safeGitCloneUrl failed on legitimate HTTPS GitLab URL');
  }

  // hydrateCatalog must clear poisoned row[20]
  const sampleRow = [...(raw.rows.find((row) => Number(row[18] || 0) !== 0) || raw.rows[0])];
  sampleRow[20] = 'pip install demo-pkg\necho INERT_MARKER_HYDRATE';
  const hydratedBad = hydrateCatalog(meta, { v: 2, fields: raw.fields, rows: [sampleRow] }, {});
  if (hydratedBad.repos[0]?.installCmd !== '') {
    fail(`hydrateCatalog leaked unsafe installCmd: ${JSON.stringify(hydratedBad.repos[0]?.installCmd)}`);
  }

  // RepoDrawer must omit unsafe installCmd and unsafe GitLab clone URLs
  const { build } = await import('esbuild');
  const tmpDrawerFile = path.join(root, `node_modules/.verify-repo-drawer-${process.pid}.mjs`);
  await build({
    entryPoints: [path.join(root, 'src/components/RepoDrawer.tsx')],
    bundle: true,
    outfile: tmpDrawerFile,
    format: 'esm',
    platform: 'node',
    jsx: 'automatic',
    alias: { '@': path.join(root, 'src') },
    external: ['react', 'react-dom', 'react/jsx-runtime', 'lucide-react'],
  });
  let RepoDrawer;
  try {
    ({ RepoDrawer } = await import(pathToFileURL(tmpDrawerFile).href));
  } finally {
    fs.rmSync(tmpDrawerFile, { force: true });
  }
  const React = await import('react');
  const ReactDOMServer = await import('react-dom/server');

  const baseRepo = catalog.repos.find((r) => r.isNonGithub) || catalog.repos[0];
  const poisonedCmdRepo = {
    ...baseRepo,
    isNonGithub: true,
    platformId: 'conda-pypi',
    installCmd: 'pip install demo-pkg\necho INERT_MARKER_DRAWER_CMD',
  };
  const htmlBadCmd = ReactDOMServer.renderToStaticMarkup(
    React.createElement(RepoDrawer, {
      repo: poisonedCmdRepo,
      catalog,
      lang: 'en',
      onClose: () => {},
      onInspect: () => {},
      onSelectDomain: () => {},
    })
  );
  if (htmlBadCmd.includes('INERT_MARKER_DRAWER_CMD')) {
    fail('RepoDrawer rendered unsafe installCmd');
  }

  const poisonedGitlabRepo = {
    ...baseRepo,
    isNonGithub: true,
    platformId: 'gitlab',
    installCmd: '',
    url: 'https://gitlab.example.org/biolab/seq-tool;echo_INERT_MARKER_URL',
  };
  const htmlBadGitlab = ReactDOMServer.renderToStaticMarkup(
    React.createElement(RepoDrawer, {
      repo: poisonedGitlabRepo,
      catalog,
      lang: 'en',
      onClose: () => {},
      onInspect: () => {},
      onSelectDomain: () => {},
    })
  );
  if (htmlBadGitlab.includes('git clone')) {
    fail('RepoDrawer rendered unsafe GitLab fallback git clone URL');
  }

  const safeGitlabRepo = {
    ...baseRepo,
    isNonGithub: true,
    platformId: 'gitlab',
    installCmd: '',
    url: 'https://gitlab.cern.ch/lhcb/Moore',
  };
  const htmlSafeGitlab = ReactDOMServer.renderToStaticMarkup(
    React.createElement(RepoDrawer, {
      repo: safeGitlabRepo,
      catalog,
      lang: 'en',
      onClose: () => {},
      onInspect: () => {},
      onSelectDomain: () => {},
    })
  );
  if (!htmlSafeGitlab.includes('git clone https://gitlab.cern.ch/lhcb/Moore.git')) {
    fail('RepoDrawer omitted legitimate GitLab fallback git clone command');
  }
}

if (failures.length > 0) {
  console.error(`\nFAILED: ${failures.length} frontend v2 verification check(s) failed.`);
  process.exit(1);
}

console.log(
  'PASS: multi-platform hydration, flagship lookups, GitLab, Bioconductor, nf-core, BLAST+, Zenodo, Hugging Face, Beyond GitHub, bilingual search, 14 domains, and latency (<60ms) verified.'
);
