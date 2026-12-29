// @vitest-environment jsdom
import { act } from 'react';
import { createRoot, type Root } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { hydrateCatalog, type LoadedCatalog } from '../data/loadCatalog';
import { CompareView } from '../components/CompareView';
import { SelectionContext, type Selection } from '../components/ToolActions';
import type { CatalogMeta, Lang } from '../types/catalog';

function buildTestCatalog(): LoadedCatalog {
  const meta: CatalogMeta = {
    v: 2,
    generated_at: '2026-01-01T00:00:00Z',
    next_scheduled_sync: '2026-01-08T00:00:00Z',
    run_mode: 'full',
    total_repos: 4,
    total_candidates_scanned: 4,
    filtered_out_count: 0,
    weekly_new_count: 0,
    weekly_rising_count: 0,
    niche_gems_count: 0,
    domains: [
      {
        id: 'genomics',
        name_zh: '基因组学',
        name_en: 'Genomics',
        desc_zh: '基因组学工具',
        desc_en: 'Genomics tools',
        icon: 'dna',
        count: 4,
        subcategories: [
          { id: 'alignment', name_zh: '序列比对', name_en: 'Alignment', count: 4 },
        ],
      },
    ],
    platforms: [{ id: 'github', name_zh: 'GitHub', name_en: 'GitHub', count: 4 }],
    languages: [{ name: 'Python', count: 4 }],
    licenses: [{ name: 'MIT', count: 4 }],
    sources: ['github_search'],
    channel_stats: { github_search: 4 },
  };

  const makeRow = (fullName: string, desc: string) => [
    fullName,
    desc,
    500,
    50,
    0,
    0,
    10,
    '2025-12-01',
    0,
    0,
    1,
    [0],
    1,
    ['bio'],
    'https://example.org',
    'v1.0.0',
    5,
    80,
    0,
    `https://github.com/${fullName}`,
    '',
  ];

  const rows = [
    makeRow('org/en-only', 'English fallback genomics toolkit'),
    makeRow('org/zh-localized', 'English original description'),
    makeRow('org/no-desc', ''),
    makeRow('org/cjk-desc', '纯中文项目简介'),
  ];

  const descZhMap: Record<string, string> = {
    'org/zh-localized': '本地化中文基因组分析工具',
  };

  return hydrateCatalog(meta, { v: 2, fields: [], rows }, descZhMap);
}

function makeSelection(lang: Lang, picked: string[]): Selection {
  return {
    lang,
    picked,
    setPicked: vi.fn(),
    library: {
      names: [],
      searches: [],
      notes: {},
      temporary: false,
      toggleSaved: vi.fn(),
      toggleSearch: vi.fn(),
      editNote: vi.fn(),
    },
  };
}

describe('CompareView BilingualDescription integration', () => {
  let container: HTMLDivElement;
  let root: Root;

  beforeEach(() => {
    (globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true;
    container = document.createElement('div');
    document.body.appendChild(container);
    root = createRoot(container);
  });

  afterEach(() => {
    act(() => {
      root.unmount();
    });
    container.remove();
    vi.restoreAllMocks();
  });

  function renderCompare(lang: Lang, picked: string[], catalog = buildTestCatalog()) {
    act(() => {
      root.render(
        <SelectionContext.Provider value={makeSelection(lang, picked)}>
          <CompareView
            catalog={catalog}
            onInspect={vi.fn()}
            onBrowse={vi.fn()}
            onExport={vi.fn()}
          />
        </SelectionContext.Provider>
      );
    });
  }

  function getDescriptionCells(): HTMLTableCellElement[] {
    const rows = Array.from(container.querySelectorAll('tbody tr'));
    const descRow = rows.find((row) => {
      const header = row.querySelector('th')?.textContent?.trim();
      return header === '简介' || header === 'Description';
    });
    expect(descRow).toBeDefined();
    return Array.from(descRow!.querySelectorAll('td'));
  }

  it('sets lang="en" on English fallback descriptions in Chinese mode and omits lang on Chinese and empty cells', () => {
    renderCompare('zh', ['org/en-only', 'org/zh-localized', 'org/no-desc']);

    const cells = getDescriptionCells();
    expect(cells).toHaveLength(3);

    // 1. English fallback description in Chinese mode -> lang="en"
    const enParagraph = cells[0].querySelector('p');
    expect(enParagraph).not.toBeNull();
    expect(enParagraph?.textContent).toBe('English fallback genomics toolkit');
    expect(enParagraph?.getAttribute('lang')).toBe('en');
    expect(enParagraph?.className).toContain('m-0');

    // 2. Chinese localized description in Chinese mode -> no lang override
    const zhParagraph = cells[1].querySelector('p');
    expect(zhParagraph).not.toBeNull();
    expect(zhParagraph?.textContent).toBe('本地化中文基因组分析工具');
    expect(zhParagraph?.hasAttribute('lang')).toBe(false);
    expect(zhParagraph?.className).toContain('m-0');

    // 3. Empty description in Chinese mode -> empty fallback label with no lang override
    const emptyParagraph = cells[2].querySelector('p');
    expect(emptyParagraph).not.toBeNull();
    expect(emptyParagraph?.hasAttribute('lang')).toBe(false);
    expect(emptyParagraph?.querySelector('.meta-line')?.textContent).toBe('未提供');
  });

  it('sets lang="zh-CN" on CJK-only descriptions in English mode and omits lang on English and empty cells', () => {
    renderCompare('en', ['org/en-only', 'org/cjk-desc', 'org/no-desc']);

    const cells = getDescriptionCells();
    expect(cells).toHaveLength(3);

    // 1. English description in English mode -> no lang override
    const enParagraph = cells[0].querySelector('p');
    expect(enParagraph).not.toBeNull();
    expect(enParagraph?.textContent).toBe('English fallback genomics toolkit');
    expect(enParagraph?.hasAttribute('lang')).toBe(false);

    // 2. CJK-only description in English mode -> lang="zh-CN"
    const cjkParagraph = cells[1].querySelector('p');
    expect(cjkParagraph).not.toBeNull();
    expect(cjkParagraph?.textContent).toBe('纯中文项目简介');
    expect(cjkParagraph?.getAttribute('lang')).toBe('zh-CN');

    // 3. Empty description in English mode -> Unknown fallback with no lang override
    const emptyParagraph = cells[2].querySelector('p');
    expect(emptyParagraph).not.toBeNull();
    expect(emptyParagraph?.hasAttribute('lang')).toBe(false);
    expect(emptyParagraph?.querySelector('.meta-line')?.textContent).toBe('Unknown');
  });
});
