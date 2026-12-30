import type { FilterState, RepoRecord, SortKey } from '../types/catalog';
import type { LoadedCatalog, SearchTextChunk } from './loadCatalog';
import { safeHttpUrl } from './safeUrl';
import { parseSearchQuery } from './searchQuery';

const SYSTEMS_LANGS = new Set(['rust', 'julia', 'c++', 'c', 'zig', 'fortran']);

// Each group holds words that mean the same thing. A named tool (Nextflow, AlphaFold) is not a synonym of its
// field: expanding it would bury the tool under thousands of loosely related hits and slow every search.
// Short abbreviations that occur inside other words ("meg" in "omega", "megahit") stay out for the same reason.
const SYNONYM_GROUPS: string[][] = [
  ['single-cell', 'single cell', 'scrna-seq', '单细胞'],
  ['spatial transcriptomics', 'spatial omics', '空间转录组', '空间组学'],
  ['rna-seq', 'transcriptomics', '转录组'],
  ['differential expression', '差异表达'],
  ['genome assembly', 'assembler', '基因组组装'],
  ['variant calling', 'variant caller', '变异检测', '变异识别'],
  ['read alignment', 'aligner', '序列比对', '读段比对'],
  ['multiple sequence alignment', 'msa', '多序列比对'],
  ['phylogenetics', 'phylogeny', 'phylogenetic', '系统发育', '进化树'],
  ['population genetics', 'coalescent', '群体遗传'],
  ['metagenomics', 'metagenome', '宏基因组'],
  ['microbiome', '16s', 'amplicon', '微生物组'],
  ['virus', 'viral', 'virome', '病毒'],
  ['epigenomics', 'methylation', 'chip-seq', 'atac-seq', '表观基因组', '甲基化'],
  ['gwas', 'genome-wide association', '全基因组关联'],
  ['cancer', 'tumor', 'oncology', '肿瘤', '癌症'],
  ['epidemiology', 'outbreak', '流行病学'],
  ['proteomics', '蛋白质组'],
  ['metabolomics', 'lipidomics', '代谢组'],
  ['mass spectrometry', 'lc-ms', '质谱'],
  ['protein structure', 'protein folding', '蛋白质结构', '蛋白折叠'],
  ['protein design', '蛋白质设计'],
  ['cryo-em', 'cryoem', '冷冻电镜'],
  ['molecular dynamics', '分子动力学'],
  ['docking', '分子对接'],
  ['ecology', '生态学'],
  ['biodiversity', 'species distribution', '生物多样性', '物种分布'],
  ['bioacoustics', 'birdsong', '生物声学'],
  ['systems biology', 'sbml', '系统生物学'],
  ['metabolic model', 'flux balance', '代谢网络', '通量平衡'],
  ['synthetic biology', '合成生物学'],
  ['crispr', 'sgrna', 'guide rna', '基因编辑'],
  ['gene regulatory network', 'grn', '基因调控网络'],
  ['microscopy', 'bioimage', '显微成像', '生物图像'],
  ['segmentation', 'cell segmentation', '细胞分割'],
  ['neuroimaging', 'fmri', 'mri', '神经影像'],
  ['eeg', 'magnetoencephalography', 'electrophysiology', '电生理', '脑电'],
  ['pose estimation', 'behavior tracking', '姿态估计', '行为分析'],
  ['protein language model', 'foundation model', '蛋白质语言模型', '基础模型'],
  ['workflow', 'pipeline', '工作流', '流程'],
  ['genome browser', '基因组浏览器'],
  ['annotation', '注释'],
  ['long-read', 'nanopore', 'pacbio', '长读长', '三代测序'],
  ['lab automation', 'liquid handling', '实验室自动化'],
  ['bioinformatics', '生物信息', '生物信息学'],
];

const SYNONYM_MAP = new Map<string, string[]>();
for (const group of SYNONYM_GROUPS) {
  for (const term of group) {
    const existing = SYNONYM_MAP.get(term) || [];
    for (const peer of group) {
      if (peer !== term && !existing.includes(peer)) existing.push(peer);
    }
    SYNONYM_MAP.set(term, existing);
  }
}

export const DEFAULT_FILTERS: FilterState = {
  q: '',
  domain: '',
  sub: '',
  platform: '',
  preset: 'all',
  lang: '',
  stars: 'all',
  freshness: 'all',
  hideArchived: true,
  source: '',
  license: '',
  sort: 'quality',
  viewMode: 'list',
  page: 1,
  pageSize: 30,
};

interface CompiledTermGroup {
  /** Variants left after dropping any that contain a shorter variant */
  minimal: string[];
  textHit: Uint8Array;
  domBits: number;
  subHit: Uint8Array;
  anySub: boolean;
  platHit: Uint8Array;
  srcBits: number;
  langHit: Uint8Array;
  /** False when no field, subfield, platform, registry or language label matched: only textHit counts */
  anyLabel: boolean;
}

function escapeRegExp(text: string): string {
  return text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

/** Index of the record whose text holds position pos in a chunk. */
function recordAt(starts: number[] | Int32Array, pos: number): number {
  let lo = 0;
  let hi = starts.length - 1;
  while (lo < hi) {
    const mid = (lo + hi + 1) >> 1;
    if (starts[mid] <= pos) lo = mid;
    else hi = mid - 1;
  }
  return lo;
}

/**
 * Sets out[id] = 1 for every record whose own text contains any of the ASCII needles in one regex pass per
 * chunk. V8 scans an alternation such as "single-cell|single cell|scrna-seq" about as fast as one needle, so a
 * synonym group costs one pass instead of one pass per spelling.
 */
function markTextHitsAny(chunks: SearchTextChunk[], needles: string[], out: Uint8Array): void {
  const re = new RegExp(needles.map(escapeRegExp).join('|'), 'g');
  for (let c = 0; c < chunks.length; c++) {
    const { text, starts, ids } = chunks[c];
    const last = starts.length - 1;
    re.lastIndex = 0;
    let m: RegExpExecArray | null;
    while ((m = re.exec(text)) !== null) {
      const lo = recordAt(starts, m.index);
      out[ids[lo]] = 1;
      if (lo === last) break;
      re.lastIndex = starts[lo + 1];
    }
  }
}

/** Sets out[id] = 1 for every record whose own text contains needle: one native scan per chunk. */
function markTextHits(chunks: SearchTextChunk[], needle: string, out: Uint8Array): void {
  const wideNeedle = /[^\u0000-\u00ff]/.test(needle);
  for (let c = 0; c < chunks.length; c++) {
    const { text, starts, ids, wide } = chunks[c];
    if (wideNeedle && !wide) continue;
    const last = starts.length - 1;
    let pos = text.indexOf(needle);
    while (pos !== -1) {
      let lo = 0;
      let hi = last;
      while (lo < hi) {
        const mid = (lo + hi + 1) >> 1;
        if (starts[mid] <= pos) lo = mid;
        else hi = mid - 1;
      }
      out[ids[lo]] = 1;
      if (lo === last) break;
      pos = text.indexOf(needle, starts[lo + 1]);
    }
  }
}

function anyVariantIn(label: string, variants: string[]): boolean {
  for (let v = 0; v < variants.length; v++) {
    if (label.includes(variants[v])) return true;
  }
  return false;
}

function recordTextOf(catalog: LoadedCatalog, id: number): string {
  const chunk = catalog.searchText[catalog.textChunk[id]];
  const k = catalog.textSlot[id];
  const end = k + 1 < chunk.starts.length ? chunk.starts[k + 1] - 1 : chunk.text.length;
  return chunk.text.slice(chunk.starts[k], end);
}

// Reuse completed terms while the user adds words, changes facets, or backspaces.
// Only full scans are reusable. Snapshot identity keeps preview hits isolated
// from the full catalog, and 16 text bitmaps cost ~1.7 MB per 105k records.
const termCache = new WeakMap<LoadedCatalog, Map<string, CompiledTermGroup>>();
const MAX_CACHED_TERMS = 16;

function compileTermGroup(
  variants: string[],
  catalog: LoadedCatalog,
  candidates: Int32Array | null,
): CompiledTermGroup {
  const key = variants[0]; // a normalized term determines its synonym group
  const cache = termCache.get(catalog);
  const hit = cache?.get(key);
  if (hit) return hit;
  const labels = catalog.searchLabels;
  // A variant that contains another variant only matches records the shorter one already matches
  const minimal = variants.filter((v, i) => !variants.some((u, j) => j !== i && u !== v && v.includes(u)));
  const textHit = new Uint8Array(catalog.repos.length);
  if (candidates === null) {
    const chunks = catalog.searchText;
    const narrow = minimal.filter((v) => !/[^\u0000-\u00ff]/.test(v));
    if (narrow.length > 1) markTextHitsAny(chunks, narrow, textHit);
    for (const v of minimal) {
      if (narrow.length <= 1 || !narrow.includes(v)) markTextHits(chunks, v, textHit);
    }
  } else {
    const isWide = minimal.map((v) => /[^\u0000-\u00ff]/.test(v));
    const chunks = catalog.searchText;
    const textChunk = catalog.textChunk;
    const textSlot = catalog.textSlot;
    for (let c = 0; c < candidates.length; c++) {
      const id = candidates[c];
      const chunk = chunks[textChunk[id]];
      const k = textSlot[id];
      const end = k + 1 < chunk.starts.length ? chunk.starts[k + 1] - 1 : chunk.text.length;
      const text = chunk.text.slice(chunk.starts[k], end);
      for (let v = 0; v < minimal.length; v++) {
        if (isWide[v] && !chunk.wide) continue;
        if (text.includes(minimal[v])) {
          textHit[id] = 1;
          break;
        }
      }
    }
  }
  let domBits = 0;
  for (let i = 0; i < labels.domains.length; i++) {
    if (anyVariantIn(labels.domains[i], variants)) domBits |= 1 << i;
  }
  const subHit = new Uint8Array(labels.subs.length);
  let anySub = false;
  for (let i = 0; i < labels.subs.length; i++) {
    if (anyVariantIn(labels.subs[i], variants)) {
      subHit[i] = 1;
      anySub = true;
    }
  }
  const platHit = new Uint8Array(labels.platforms.length);
  let anyPlat = false;
  for (let i = 0; i < labels.platforms.length; i++) {
    if (anyVariantIn(labels.platforms[i], variants)) {
      platHit[i] = 1;
      anyPlat = true;
    }
  }
  let srcBits = 0;
  for (let i = 0; i < labels.registrySources.length; i++) {
    const entry = labels.registrySources[i];
    if (anyVariantIn(entry.token, variants)) srcBits |= entry.bit;
  }
  const langHit = new Uint8Array(labels.langs.length);
  let anyLang = false;
  for (let i = 0; i < labels.langs.length; i++) {
    if (anyVariantIn(labels.langs[i], variants)) {
      langHit[i] = 1;
      anyLang = true;
    }
  }
  const anyLabel = domBits !== 0 || anySub || srcBits !== 0 || anyPlat || anyLang;
  const group = { minimal, textHit, domBits, subHit, anySub, platHit, srcBits, langHit, anyLabel };
  if (!candidates && key.length <= 128) {
    const entries = cache ?? new Map<string, CompiledTermGroup>();
    if (entries.size >= MAX_CACHED_TERMS) {
      const first = entries.keys().next();
      if (!first.done) entries.delete(first.value);
    }
    entries.set(key, group);
    if (!cache) termCache.set(catalog, entries);
  }
  return group;
}

// Narrow to candidate records once they are under 1/6 of the catalog: per-record tests beat a full scan there
const NARROW_SCAN_RATIO = 6;

const SORT_CACHE_THRESHOLD = 1024;
type CachedSortKey = Exclude<SortKey, 'quality'>;
const sortOrderCache = new WeakMap<LoadedCatalog, Partial<Record<CachedSortKey, Int32Array>>>();
let sortMaskScratch = new Uint8Array(0);
function getSortMaskBuffer(len: number): Uint8Array {
  if (sortMaskScratch.length < len) sortMaskScratch = new Uint8Array(len);
  return sortMaskScratch;
}

function compareRecords(a: RepoRecord, b: RepoRecord, sort: CachedSortKey): number {
  if (sort === 'stars') {
    // Stars and citations are different units: rank repository stars/likes first, papers by citations after.
    const sa = a.metric === 'citations' ? -1 : a.stars;
    const sb = b.metric === 'citations' ? -1 : b.stars;
    return sb - sa || b.quality - a.quality;
  }
  if (sort === 'citations') {
    const ca = a.metric === 'citations' ? a.stars : -1;
    const cb = b.metric === 'citations' ? b.stars : -1;
    return cb - ca || b.quality - a.quality;
  }
  if (sort === 'pushed') {
    return a.pushedDays - b.pushedDays || b.stars - a.stars;
  }
  if (sort === 'rising') {
    return b.starsDelta - a.starsDelta || a.pushedDays - b.pushedDays || b.stars - a.stars;
  }
  if (sort === 'created') {
    return b.createdDateNum - a.createdDateNum || b.stars - a.stars;
  }
  if (sort === 'name') {
    // Plain code-unit order: localeCompare costs about 100 ms on 80,000 names
    return a.fullNameLower < b.fullNameLower ? -1 : a.fullNameLower > b.fullNameLower ? 1 : 0;
  }
  return 0;
}

function getSortedOrder(catalog: LoadedCatalog, sort: CachedSortKey): Int32Array {
  let byMode = sortOrderCache.get(catalog);
  const cached = byMode?.[sort];
  if (cached) return cached;
  const list = catalog.repos;
  const order = new Int32Array(list.length);
  for (let i = 0; i < list.length; i++) order[i] = i;
  order.sort((a, b) => compareRecords(list[a], list[b], sort) || a - b);
  if (!byMode) {
    byMode = {};
    sortOrderCache.set(catalog, byMode);
  }
  byMode[sort] = order;
  return order;
}

let candidateScratch = new Int32Array(0);
function getCandidateBuffer(len: number): Int32Array {
  if (candidateScratch.length < len) candidateScratch = new Int32Array(len);
  return candidateScratch;
}

/** A record matches a term group through a label (field, subfield, platform, registry, language) or its text. */
function groupMatches(cg: CompiledTermGroup, r: RepoRecord): boolean {
  const effDom = r.domMask !== 0 ? r.domMask : 1 << r.primaryDomIdx;
  if (
    (cg.domBits & effDom) !== 0 ||
    cg.platHit[r.platformIdx] === 1 ||
    (cg.srcBits & r.srcMask) !== 0 ||
    cg.langHit[r.langIdx] === 1
  ) {
    return true;
  }
  if (cg.anySub) {
    for (let k = 0; k < r.subIdxs.length; k++) {
      if (cg.subHit[r.subIdxs[k]] === 1) return true;
    }
  }
  return cg.textHit[r.id] === 1;
}

// A literal phrase has to occur inside a single original field. Joined text
// chunks alone would let "foo bar" match a name ending in foo and a description
// starting with bar, or two unrelated topic tags.
function containsPhrase(r: RepoRecord, value: string, catalog: LoadedCatalog): boolean {
  return r.fullNameLower.includes(value) || r.descLower.includes(value)
    || (r.topicsLower.includes(value) && r.topics.some(topic => topic.toLowerCase().includes(value)))
    || !!catalog.descZhMap[r.fullNameLower]?.toLowerCase().includes(value);
}

export function filterAndSortRepos(catalog: LoadedCatalog, filters: FilterState): RepoRecord[] {
  const pq = parseSearchQuery(filters.q, catalog, SYNONYM_MAP);
  const domIdx = filters.domain ? catalog.domainIdxById[filters.domain] : undefined;
  const subIdx = filters.sub ? catalog.subIdxById[filters.sub] : undefined;
  const platIdx = filters.platform ? catalog.platformIdxById[filters.platform] : undefined;
  const srcIdx = filters.source ? catalog.sourceIdxById[filters.source] : undefined;
  if ((filters.domain && !Number.isInteger(domIdx)) || (filters.sub && !Number.isInteger(subIdx))
    || (filters.platform && !Number.isInteger(platIdx)) || (filters.source && !Number.isInteger(srcIdx))) return [];
  const domBit = domIdx !== undefined ? 1 << domIdx : 0;
  const srcBit = srcIdx !== undefined ? 1 << srcIdx : 0;
  const langFilter = filters.lang.toLowerCase();
  const licFilter = filters.license.toLowerCase();

  // Apply all structured constraints first. Keep only ids in this synchronous,
  // reusable scratch buffer; result arrays and cached bitmaps never alias it.
  const list = catalog.repos;
  const ids = getCandidateBuffer(list.length);
  let count = 0;
  const langs = catalog.searchLabels.langs;
  const langPos = langFilter && langFilter !== 'other' ? langs.indexOf(langFilter) : -1;
  const langIdx = langPos >= 0 && langs.lastIndexOf(langFilter) === langPos ? langPos : -1;
  nextRecord: for (let i = 0; i < list.length; i++) {
    const r = list[i];
    if (filters.hideArchived && r.isArchived) continue;
    if (domBit && ((r.domMask || (1 << r.primaryDomIdx)) & domBit) === 0) continue;
    if (subIdx !== undefined && !r.subIdxs.includes(subIdx)) continue;
    if (platIdx !== undefined && r.platformIdx !== platIdx) continue;
    if (srcBit && (r.srcMask & srcBit) === 0) continue;
    if (langIdx >= 0 ? r.langIdx !== langIdx : langFilter && r.langLower !== langFilter) continue;
    if (licFilter && r.licenseLower !== licFilter) continue;

    // Quick preset
    switch (filters.preset) {
      case 'beyond-github':
        if (!r.isNonGithub) continue;
        break;
      case 'niche':
        if (!r.isNicheGem) continue;
        break;
      case 'new':
        if (!r.isNew) continue;
        break;
      case 'active90':
        if (r.pushedDays > 90 || r.isArchived) continue;
        break;
      case 'joss':
        if (!r.isJoss) continue;
        break;
      case 'systems':
        if (!SYSTEMS_LANGS.has(r.langLower)) continue;
        break;
      case 'awesome':
        if (!r.isAwesome) continue;
        break;
    }

    // Star buckets exclude citation counts.
    const sv = r.metric === 'citations' ? -1 : r.stars;
    switch (filters.stars) {
      case '500+':
        if (sv < 500) continue;
        break;
      case '100-499':
        if (sv < 100 || sv > 499) continue;
        break;
      case '20-99':
        if (sv < 20 || sv > 99) continue;
        break;
      case '1-19':
        if (sv < 1 || sv > 19) continue;
        break;
    }

    // Freshness
    if (filters.freshness === '30d' && r.pushedDays > 30) continue;
    if (filters.freshness === '180d' && r.pushedDays > 180) continue;
    if (filters.freshness === '365d' && r.pushedDays > 365) continue;

    for (const test of pq.metadata) {
      if (!test(r)) continue nextRecord;
    }
    ids[count++] = r.id;
  }
  if (!count) return [];

  // Tighten candidates after every term; broad groups use joined chunk scans.
  // Selective groups only examine survivors and must not enter the full-hit cache.
  const compiled: CompiledTermGroup[] = [];
  const termGroupCount = pq.termGroups.length;
  for (const variants of pq.termGroups) {
    const narrow = count * NARROW_SCAN_RATIO < list.length;
    const group = compileTermGroup(variants, catalog, narrow ? ids.subarray(0, count) : null);
    compiled.push(group);
    let kept = 0;
    for (let i = 0; i < count; i++) {
      const id = ids[i];
      if (group.anyLabel ? groupMatches(group, list[id]) : group.textHit[id] === 1) ids[kept++] = id;
    }
    if (!kept) return [];
    count = kept;
  }

  for (const { value, negated } of pq.phrases) {
    let kept = 0;
    for (let i = 0; i < count; i++) {
      const id = ids[i];
      if (containsPhrase(list[id], value, catalog) !== negated) ids[kept++] = id;
    }
    if (!kept) return [];
    count = kept;
  }

  if (pq.negTerms.length) {
    let kept = 0;
    if (count * NARROW_SCAN_RATIO < list.length) {
      for (let i = 0; i < count; i++) {
        const id = ids[i];
        if (!anyVariantIn(recordTextOf(catalog, id), pq.negTerms)) ids[kept++] = id;
      }
    } else {
      const negHit = new Uint8Array(list.length);
      const narrowNeg = pq.negTerms.filter((v) => !/[^\u0000-\u00ff]/.test(v));
      if (narrowNeg.length > 1) markTextHitsAny(catalog.searchText, narrowNeg, negHit);
      for (const neg of pq.negTerms) {
        if (narrowNeg.length <= 1 || !narrowNeg.includes(neg)) markTextHits(catalog.searchText, neg, negHit);
      }
      for (let i = 0; i < count; i++) {
        const id = ids[i];
        if (!negHit[id]) ids[kept++] = id;
      }
    }
    count = kept;
  }
  if (filters.sort !== 'quality' && count > SORT_CACHE_THRESHOLD) {
    const order = getSortedOrder(catalog, filters.sort);
    const out: RepoRecord[] = new Array(count);
    if (count === list.length) {
      for (let i = 0; i < order.length; i++) out[i] = list[order[i]];
      return out;
    }
    const mask = getSortMaskBuffer(list.length);
    mask.fill(0, 0, list.length);
    for (let i = 0; i < count; i++) mask[ids[i]] = 1;
    for (let i = 0, k = 0; i < order.length; i++) {
      const id = order[i];
      if (mask[id]) out[k++] = list[id];
    }
    return out;
  }

  const out: RepoRecord[] = new Array(count);
  for (let i = 0; i < count; i++) out[i] = list[ids[i]];

  // Sort
  if (filters.sort === 'quality') {
    if (termGroupCount === 0) {
      // Already pre-sorted by quality desc
      return out;
    }
    // Precompute relevance boost once per match (O(M)) for instant sorting on 20k+ catalogs
    const primaryTerms = pq.termGroups.map((g) => g[0]);
    const qJoined = primaryTerms.join(' ');
    const slashQ = `/${qJoined}`;
    const boost = new Uint8Array(list.length);
    for (let i = 0; i < out.length; i++) {
      const r = out[i];
      let b = 0;
      // Names with spaces are paper or record titles (Zenodo, swMATH): a hit there is not a name hit
      const titleLike = r.fullNameLower.includes(' ');
      if (r.fullNameLower === qJoined || r.fullNameLower.endsWith(slashQ)) {
        // A generic word ("blast") names many abandoned repos: only established ones take the top slot
        if (r.quality >= 50) b += 60;
      } else if (!titleLike && r.fullNameLower.includes(qJoined)) {
        b += 40;
      }
      let nameHits = 0;
      let directAll = true;
      // Synonyms count as direct hits: a tool described as "single-cell" ranks for 单细胞
      for (let t = 0; t < termGroupCount; t++) {
        const cg = compiled[t];
        let inName = false;
        for (let v = 0; v < cg.minimal.length && !titleLike; v++) {
          if (r.fullNameLower.includes(cg.minimal[v])) {
            inName = true;
            break;
          }
        }
        if (inName) {
          nameHits++;
        } else if (cg.textHit[r.id] !== 1 && cg.langHit[r.langIdx] !== 1) {
          directAll = false;
        }
      }
      b += nameHits > 3 ? 30 : nameHits * 10;
      if (directAll) b += 15;
      if (r.id >= 0 && r.id < boost.length) {
        boost[r.id] = b;
      }
    }
    out.sort((a, b) => {
      const diff = boost[b.id] - boost[a.id];
      if (diff !== 0) return diff;
      return b.quality - a.quality || b.stars - a.stars;
    });
  } else {
    const sort = filters.sort;
    out.sort((a, b) => compareRecords(a, b, sort));
  }

  return out;
}

// Build posting lists lazily. Most users never request related tools, and a
// preview catalog must not contribute candidates to the full catalog.
interface RelatedIndex {
  domains: number[][];
  subs: number[][];
}
const relatedIndexes = new WeakMap<LoadedCatalog, RelatedIndex>();

function relatedIndex(catalog: LoadedCatalog): RelatedIndex {
  const cached = relatedIndexes.get(catalog);
  if (cached) return cached;
  const domains: number[][] = [];
  const subs: number[][] = [];
  for (const r of catalog.repos) {
    (domains[r.primaryDomIdx] ??= []).push(r.id);
    for (const sub of r.subIdxs) (subs[sub] ??= []).push(r.id);
  }
  const index = { domains, subs };
  relatedIndexes.set(catalog, index);
  return index;
}

/** Keep a bounded top list, using shared topics and subfields before quality. */
export function findSimilarRepos(catalog: LoadedCatalog, target: RepoRecord, limit = 6): RepoRecord[] {
  if (!Number.isFinite(limit) || limit < 1) return [];
  limit = Math.floor(limit);

  const { domains, subs } = relatedIndex(catalog);
  const overlap = new Uint8Array(catalog.repos.length);
  const ids: number[] = [];
  for (const sub of new Set(target.subIdxs)) {
    for (const id of subs[sub] ?? []) {
      if (overlap[id]++ === 0) ids.push(id);
    }
  }
  for (const id of domains[target.primaryDomIdx] ?? []) {
    if (!overlap[id]) ids.push(id);
  }

  const tags = new Set(target.topics.filter(t => t !== target.langLower && t !== target.platformId));
  const top: { repo: RepoRecord; score: number }[] = [];
  for (const id of ids) {
    const r = catalog.repos[id];
    if (r.id === target.id || r.isArchived) continue;

    let shared = 0;
    if (tags.size) {
      for (const tag of r.topics) if (tags.has(tag)) shared++;
    }
    // Saturate overlap so heavily tagged projects do not dominate the list.
    const score = (r.primaryDomIdx === target.primaryDomIdx ? 4 : 0)
      + Math.min(3, overlap[id]) * 6 + Math.min(4, shared) * 3
      + (target.langLower !== 'other' && r.langLower === target.langLower ? 1 : 0) + r.quality / 100;
    if (top.length === limit && score < top[limit - 1].score) continue;
    if (r.fullNameLower === target.fullNameLower || (target.url && r.url === target.url)) continue;
    let at = top.length;
    while (at > 0 && score > top[at - 1].score) at--;
    if (at === limit) continue;
    top.splice(at, 0, { repo: r, score });
    if (top.length > limit) top.pop();
  }
  return top.map(hit => hit.repo);
}

/**
 * CSV for spreadsheets. Descriptions and names are crawled third-party text, so a cell that starts
 * with = + - @ (or a tab/CR) is prefixed with ' to stop Excel/Sheets from running it as a formula.
 * A UTF-8 BOM makes Excel read Chinese and other non-ASCII text correctly.
 * Keep the original column order and put each counter in its own unit. A blank
 * cell means that metric does not apply, whereas a recorded zero stays zero.
 */
export function exportReposAsCsv(catalog: LoadedCatalog, repos: RepoRecord[]): string {
  const esc = (raw: string) => {
    const v = /^[=+\-@\t\r]/.test(raw) ? `'${raw}` : raw;
    return `"${v.replace(/"/g, '""')}"`;
  };
  const lines = [
    'full_name,platform,url,stars,forks,language,license,primary_domain,release_tag,install_cmd,pushed_days_ago,description,metric,citations,likes',
  ];
  for (const r of repos) {
    const dom = catalog.domainIdByIdx[r.primaryDomIdx] || '';
    lines.push(
      [
        esc(r.fullName),
        esc(r.platformId),
        esc(safeHttpUrl(r.url)),
        r.metric === 'stars' ? r.stars : '',
        r.forks,
        esc(r.language),
        esc(r.license),
        esc(dom),
        esc(r.releaseTag),
        esc(r.installCmd),
        r.pushedDays,
        esc(r.desc),
        r.metric,
        r.metric === 'citations' ? r.stars : '',
        r.metric === 'likes' ? r.stars : '',
      ].join(',')
    );
  }
  return '\uFEFF' + lines.join('\r\n');
}
