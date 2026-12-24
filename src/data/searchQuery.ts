import type { RepoRecord } from '../types/catalog';
import type { LoadedCatalog } from './loadCatalog';

type Predicate = (repo: RepoRecord) => boolean;

interface Token {
  op: string;
  value: string;
  negated: boolean;
  quoted: boolean;
}

// Preserve the field prefix and leading minus when a value contains whitespace.
// The closing quote is optional so a partially typed phrase already finds results.
function* tokens(query: string): Generator<Token> {
  const input = query.replace(/\0/g, ' ').replace(/[“”]/g, '"').toLowerCase();
  const seen = new Set<string>();
  for (const match of input.matchAll(/(-?)(?:([a-z]+):)?(?:"([^"]*)"?|(\S+))/g)) {
    const [raw, minus, op, quoted, bare] = match;
    const value = (quoted ?? bare).trim();
    if (!value || seen.has(raw)) continue;
    seen.add(raw);
    yield { op: op ?? '', value, negated: !!minus, quoted: quoted !== undefined };
  }
}

/** Highlight only positive text, including a phrase or a scoped name/topic match. */
export function highlightTerms(query: string): string[] {
  const terms: string[] = [];
  for (const { op, value, negated } of tokens(query)) {
    if (!negated && (!op || op === 'name' || op === 'topic') && value.length >= 2) terms.push(value);
    if (terms.length === 8) break;
  }
  return terms.sort((a, b) => b.length - a.length);
}

// Presence is about the data supplied by a registry, not license compatibility.
function supplied(value: string): boolean {
  const field = value.trim();
  return !!field && !/^(?:unknown|unspecified|noassertion|none|null|n\/a|-)$/i.test(field);
}

function fieldTest(op: string, value: string, catalog: LoadedCatalog): Predicate | undefined {
  switch (op) {
    case 'lang':
    case 'language': {
      const lang = value === 'cpp' ? 'c++' : value === 'js' ? 'javascript' : value === 'ts' ? 'typescript' : value;
      // Prefer exact language names so excluding Java preserves JavaScript.
      const exact = lang.length < 3 || catalog.searchLabels.langs.includes(lang);
      return exact ? r => r.langLower === lang : r => r.langLower.includes(lang);
    }
    case 'lic':
    case 'license':
      return r => r.licenseLower.includes(value);
    case 'plat':
    case 'platform': {
      const id = catalog.platforms.find(p => p.id === value)?.id ?? catalog.platforms.find(p => p.id.includes(value))?.id;
      return r => r.platformId === id;
    }
    case 'dom':
    case 'domain': {
      const domains = catalog.meta.domains;
      let idx = domains.findIndex(d => d.id === value);
      if (idx < 0) idx = domains.findIndex(
        d => d.id.includes(value) || d.name_en.toLowerCase().includes(value) || d.name_zh.toLowerCase().includes(value),
      );
      const bit = idx < 0 ? 0 : 1 << idx;
      return r => ((r.domMask || (1 << r.primaryDomIdx)) & bit) !== 0;
    }
    case 'source': {
      const idx = catalog.meta.sources.findIndex(id => id.toLowerCase() === value);
      const bit = idx < 0 ? 0 : 1 << idx;
      return r => (r.srcMask & bit) !== 0;
    }
    case 'stars':
    case 'star': {
      const parts = /^(>=|<=|>|<)?(\d+)$/.exec(value);
      if (!parts) return;
      const threshold = Number(parts[2]);
      const cmp = parts[1] ?? '>=';
      const min = cmp === '>' ? threshold + 1 : cmp === '>=' ? threshold : 0;
      const max = cmp === '<' ? threshold - 1 : cmp === '<=' ? threshold : Infinity;
      return r => r.metric !== 'citations' && r.stars >= min && r.stars <= max;
    }
    case 'is':
      if (value === 'unarchived') return r => !r.isArchived;
      return;
    case 'name':
      return r => r.fullNameLower.includes(value);
    case 'topic':
      return r => r.topicsLower.includes(value) && r.topics.some(topic => topic.toLowerCase() === value);
    case 'has':
      switch (value) {
        case 'release': return r => supplied(r.releaseTag);
        case 'license': return r => supplied(r.license);
        case 'homepage': return r => !!r.homepage;
        case 'install': return r => supplied(r.installCmd);
        case 'topics': return r => r.topics.length > 0;
        case 'zh': return r => !!catalog.descZhMap[r.fullNameLower]?.trim();
      }
  }
}

export function parseSearchQuery(query: string, catalog: LoadedCatalog, synonyms: Map<string, string[]>) {
  const metadata: Predicate[] = [];
  const termGroups: string[][] = [];
  const negTerms: string[] = [];
  const phrases: { value: string; negated: boolean }[] = [];
  for (const { op, value, negated, quoted } of tokens(query)) {
    if (negated && !op && !quoted && value === 'archived') {
      metadata.push(r => !r.isArchived);
      continue;
    }
    const test = op && fieldTest(op, value, catalog);
    if (test) {
      metadata.push(negated ? r => !test(r) : test);
      continue;
    }
    // An unknown prefix can be part of a registry name, e.g. zenodo:123.
    const term = op ? op + ':' + value : value;
    if (quoted) phrases.push({ value: term, negated });
    else if (negated) negTerms.push(term);
    else termGroups.push([term, ...(synonyms.get(term) ?? [])]);
  }
  return { metadata, termGroups, negTerms, phrases };
}
