import type { FilterState, RepoRecord } from '../types/catalog';
import type { LoadedCatalog, SearchLabels, SearchTextChunk } from './loadCatalog';
import { safeHttpUrl } from './safeUrl';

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

interface ParsedQuery {
  termGroups: string[][];
  negTerms: string[];
  opLang: string;
  opLicense: string;
  opPlatform: string;
  opDomainBit: number;
  opDomainImpossible: boolean;
  starsMin: number;
  starsMax: number;
  excludeArchivedOp: boolean;
}

function parseSearchQuery(rawQ: string, catalog: LoadedCatalog): ParsedQuery {
  const parsed: ParsedQuery = {
    termGroups: [],
    negTerms: [],
    opLang: '',
    opLicense: '',
    opPlatform: '',
    opDomainBit: 0,
    opDomainImpossible: false,
    starsMin: -1,
    starsMax: Infinity,
    excludeArchivedOp: false,
  };
  const trimmed = rawQ.trim();
  if (!trimmed) return parsed;

  const tokens: string[] = [];
  const tokenRe = /"([^"]+)"|(\S+)/g;
  let m: RegExpExecArray | null;
  while ((m = tokenRe.exec(trimmed)) !== null) {
    const val = (m[1] ?? m[2] ?? '').trim().toLowerCase();
    if (val) tokens.push(val);
  }

  for (const tok of tokens) {
    if (tok === '-archived' || tok === 'is:unarchived') {
      parsed.excludeArchivedOp = true;
      continue;
    }
    const colonIdx = tok.indexOf(':');
    if (colonIdx > 0 && !tok.startsWith('-')) {
      const op = tok.slice(0, colonIdx);
      const val = tok.slice(colonIdx + 1);
      if (val) {
        if (op === 'lang' || op === 'language') {
          parsed.opLang = val === 'cpp' ? 'c++' : val === 'js' ? 'javascript' : val === 'ts' ? 'typescript' : val;
          continue;
        }
        if (op === 'license' || op === 'lic') {
          parsed.opLicense = val;
          continue;
        }
        if (op === 'platform' || op === 'plat') {
          parsed.opPlatform = val;
          continue;
        }
        if (op === 'domain' || op === 'dom') {
          let domIdx = catalog.domainIdxById[val];
          if (domIdx === undefined) {
            const found = catalog.meta.domains.find(
              (d) => d.id.includes(val) || d.name_en.toLowerCase().includes(val) || d.name_zh.toLowerCase().includes(val),
            );
            if (found) domIdx = catalog.domainIdxById[found.id];
          }
          if (domIdx !== undefined) {
            parsed.opDomainBit = 1 << domIdx;
          } else {
            parsed.opDomainImpossible = true;
          }
          continue;
        }
        if (op === 'stars' || op === 'star') {
          const sm = /^(>=|<=|>|<)?(\d+)$/.exec(val);
          if (sm) {
            const cmp = sm[1] || '>=';
            const n = Number(sm[2]);
            if (cmp === '>') parsed.starsMin = Math.max(parsed.starsMin, n + 1);
            else if (cmp === '>=') parsed.starsMin = Math.max(parsed.starsMin, n);
            else if (cmp === '<') parsed.starsMax = Math.min(parsed.starsMax, n - 1);
            else if (cmp === '<=') parsed.starsMax = Math.min(parsed.starsMax, n);
            continue;
          }
        }
      }
    }

    if (tok.startsWith('-') && tok.length > 1) {
      parsed.negTerms.push(tok.slice(1));
      continue;
    }

    const syns = SYNONYM_MAP.get(tok);
    parsed.termGroups.push(syns ? [tok, ...syns] : [tok]);
  }

  return parsed;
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

function compileTermGroup(
  variants: string[],
  labels: SearchLabels,
  chunks: SearchTextChunk[],
  size: number,
): CompiledTermGroup {
  // A variant that contains another variant only matches records the shorter one already matches
  const minimal = variants.filter((v, i) => !variants.some((u, j) => j !== i && u !== v && v.includes(u)));
  const textHit = new Uint8Array(size);
  const narrow = minimal.filter((v) => !/[^\u0000-\u00ff]/.test(v));
  if (narrow.length > 1) markTextHitsAny(chunks, narrow, textHit);
  for (const v of minimal) {
    if (narrow.length <= 1 || !narrow.includes(v)) markTextHits(chunks, v, textHit);
  }
  let domBits = 0;
  labels.domains.forEach((d, i) => {
    if (anyVariantIn(d, variants)) domBits |= 1 << i;
  });
  const subHit = new Uint8Array(labels.subs.length);
  let anySub = false;
  labels.subs.forEach((sub, i) => {
    if (anyVariantIn(sub, variants)) {
      subHit[i] = 1;
      anySub = true;
    }
  });
  const platHit = new Uint8Array(labels.platforms.length);
  labels.platforms.forEach((p, i) => {
    if (anyVariantIn(p, variants)) platHit[i] = 1;
  });
  let srcBits = 0;
  for (const entry of labels.registrySources) {
    if (anyVariantIn(entry.token, variants)) srcBits |= entry.bit;
  }
  const langHit = new Uint8Array(labels.langs.length);
  labels.langs.forEach((l, i) => {
    if (anyVariantIn(l, variants)) langHit[i] = 1;
  });
  return { minimal, textHit, domBits, subHit, anySub, platHit, srcBits, langHit };
}

export function filterAndSortRepos(catalog: LoadedCatalog, filters: FilterState): RepoRecord[] {
  const pq = parseSearchQuery(filters.q, catalog);
  if (pq.opDomainImpossible) return [];

  const domIdx = filters.domain ? catalog.domainIdxById[filters.domain] : undefined;
  const domBit = domIdx !== undefined ? 1 << domIdx : 0;

  const subIdx = filters.sub ? catalog.subIdxById[filters.sub] : undefined;

  let platIdx: number | undefined;
  if (filters.platform) {
    platIdx = catalog.platformIdxById[filters.platform];
    if (platIdx === undefined) return [];
  }

  let opPlatIdx: number | undefined;
  if (pq.opPlatform) {
    opPlatIdx = catalog.platformIdxById[pq.opPlatform];
    if (opPlatIdx === undefined) {
      const matchedPlat = catalog.platforms.find((p) => p.id.includes(pq.opPlatform));
      if (matchedPlat) opPlatIdx = catalog.platformIdxById[matchedPlat.id];
      else return [];
    }
  }

  const srcIdx = filters.source ? catalog.sourceIdxById[filters.source] : undefined;
  const srcBit = srcIdx !== undefined ? 1 << srcIdx : 0;

  const langFilter = filters.lang ? filters.lang.toLowerCase() : '';
  const licFilter = filters.license ? filters.license.toLowerCase() : '';

  const out: RepoRecord[] = [];
  const list = catalog.repos;
  const termGroupCount = pq.termGroups.length;
  const negCount = pq.negTerms.length;
  const hasStarOp = pq.starsMin >= 0 || pq.starsMax < Infinity;
  const compiled = pq.termGroups.map((variants) =>
    compileTermGroup(variants, catalog.searchLabels, catalog.searchText, list.length),
  );
  let negHit: Uint8Array | null = null;
  if (negCount > 0) {
    negHit = new Uint8Array(list.length);
    const narrowNeg = pq.negTerms.filter((v) => !/[^\u0000-\u00ff]/.test(v));
    if (narrowNeg.length > 1) markTextHitsAny(catalog.searchText, narrowNeg, negHit);
    for (const neg of pq.negTerms) {
      if (narrowNeg.length <= 1 || !narrowNeg.includes(neg)) markTextHits(catalog.searchText, neg, negHit);
    }
  }

  for (let i = 0; i < list.length; i++) {
    const r = list[i];

    if ((filters.hideArchived || pq.excludeArchivedOp) && r.isArchived) continue;
    if (domBit && (r.domMask & domBit) === 0) continue;
    if (pq.opDomainBit && (r.domMask & pq.opDomainBit) === 0) continue;
    if (subIdx !== undefined && !r.subIdxs.includes(subIdx)) continue;
    if (platIdx !== undefined && r.platformIdx !== platIdx) continue;
    if (opPlatIdx !== undefined && r.platformIdx !== opPlatIdx) continue;
    if (srcBit && (r.srcMask & srcBit) === 0) continue;
    if (langFilter && r.langLower !== langFilter) continue;
    if (pq.opLang && (pq.opLang.length < 3 ? r.langLower !== pq.opLang : !r.langLower.includes(pq.opLang))) continue;
    if (licFilter && r.licenseLower !== licFilter) continue;
    if (pq.opLicense && r.licenseLower !== pq.opLicense && !r.licenseLower.includes(pq.opLicense)) continue;
    // `stars` holds citations for papers: star filters only apply to repository stars / likes.
    const sv = r.metric === 'citations' ? -1 : r.stars;
    if (hasStarOp && (sv < 0 || sv < pq.starsMin || sv > pq.starsMax)) continue;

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

    // Star buckets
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

    if (negHit !== null && negHit[r.id] === 1) continue;

    // Multi-term keyword + bilingual synonym match: label hits (domain, subfield, platform, registry,
    // language) are bitmask tests compiled once per query; only the record's own text is scanned
    if (termGroupCount > 0) {
      const effDom = r.domMask !== 0 ? r.domMask : 1 << r.primaryDomIdx;
      let matchedAll = true;
      for (let g = 0; g < termGroupCount; g++) {
        const cg = compiled[g];
        let matchedGroup =
          (cg.domBits & effDom) !== 0 ||
          cg.platHit[r.platformIdx] === 1 ||
          (cg.srcBits & r.srcMask) !== 0 ||
          cg.langHit[r.langIdx] === 1;
        if (!matchedGroup && cg.anySub) {
          for (let k = 0; k < r.subIdxs.length; k++) {
            if (cg.subHit[r.subIdxs[k]] === 1) {
              matchedGroup = true;
              break;
            }
          }
        }
        if (!matchedGroup && cg.textHit[r.id] === 1) matchedGroup = true;
        if (!matchedGroup) {
          matchedAll = false;
          break;
        }
      }
      if (!matchedAll) continue;
    }

    out.push(r);
  }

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
  } else if (filters.sort === 'stars') {
    // Stars and citations are different units: rank repository stars/likes first, papers by citations after.
    const starOf = (r: RepoRecord) => (r.metric === 'citations' ? -1 : r.stars);
    out.sort((a, b) => starOf(b) - starOf(a) || b.quality - a.quality);
  } else if (filters.sort === 'citations') {
    const citeOf = (r: RepoRecord) => (r.metric === 'citations' ? r.stars : -1);
    out.sort((a, b) => citeOf(b) - citeOf(a) || b.quality - a.quality);
  } else if (filters.sort === 'pushed') {
    out.sort((a, b) => a.pushedDays - b.pushedDays || b.stars - a.stars);
  } else if (filters.sort === 'rising') {
    out.sort((a, b) => b.starsDelta - a.starsDelta || a.pushedDays - b.pushedDays || b.stars - a.stars);
  } else if (filters.sort === 'created') {
    out.sort((a, b) => b.createdDate.localeCompare(a.createdDate) || b.stars - a.stars);
  } else if (filters.sort === 'name') {
    // Plain code-unit order: localeCompare costs about 100 ms on 80,000 names
    out.sort((a, b) => (a.fullNameLower < b.fullNameLower ? -1 : a.fullNameLower > b.fullNameLower ? 1 : 0));
  }

  return out;
}

export function findSimilarRepos(catalog: LoadedCatalog, target: RepoRecord, limit = 6): RepoRecord[] {
  const targetSubSet = new Set(target.subIdxs);
  const scored: { repo: RepoRecord; sim: number }[] = [];

  for (const r of catalog.repos) {
    if (r.id === target.id) continue;
    let sim = 0;
    if (r.primaryDomIdx === target.primaryDomIdx) sim += 3;
    for (const s of r.subIdxs) {
      if (targetSubSet.has(s)) sim += 4;
    }
    if (sim > 0) {
      scored.push({ repo: r, sim: sim * 10 + Math.min(10, Math.log10(r.stars + 1) * 2) });
    }
  }

  scored.sort((a, b) => b.sim - a.sim);
  return scored.slice(0, limit).map((x) => x.repo);
}

/**
 * CSV for spreadsheets. Descriptions and names are crawled third-party text, so a cell that starts
 * with = + - @ (or a tab/CR) is prefixed with ' to stop Excel/Sheets from running it as a formula.
 * A UTF-8 BOM makes Excel read Chinese and other non-ASCII text correctly.
 */
export function exportReposAsCsv(catalog: LoadedCatalog, repos: RepoRecord[]): string {
  const esc = (raw: string) => {
    const v = /^[=+\-@\t\r]/.test(raw) ? `'${raw}` : raw;
    return `"${v.replace(/"/g, '""')}"`;
  };
  const lines = [
    'full_name,platform,url,stars,forks,language,license,primary_domain,release_tag,install_cmd,pushed_days_ago,description',
  ];
  for (const r of repos) {
    const dom = catalog.domainIdByIdx[r.primaryDomIdx] || '';
    lines.push(
      [
        esc(r.fullName),
        esc(r.platformId),
        esc(safeHttpUrl(r.url)),
        r.stars,
        r.forks,
        esc(r.language),
        esc(r.license),
        esc(dom),
        esc(r.releaseTag),
        esc(r.installCmd),
        r.pushedDays,
        esc(r.desc),
      ].join(',')
    );
  }
  return '\uFEFF' + lines.join('\r\n');
}
