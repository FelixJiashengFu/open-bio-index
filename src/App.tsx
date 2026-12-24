import { useCallback, useDeferredValue, useEffect, useMemo, useRef, useState } from 'react';
import { SelectionContext } from './components/ToolActions';
import { Collections } from './components/Collections';
import { LibraryView, SearchActions } from './components/LibraryView';
import { CompareBar, CompareView } from './components/CompareView';
import { useLibrary } from './hooks/useLibrary';
import { DomainAtlas } from './components/DomainAtlas';
import { FilterSidebar } from './components/FilterSidebar';
import { Divider, Rails } from './components/Frame';
import { Header } from './components/Header';
import { Hero } from './components/Hero';
import { InsightsView, WeeklyView } from './components/InsightsView';
import { LiveAnnouncerProvider, useLiveAnnouncer } from './components/LiveAnnouncer';
import { Pagination } from './components/Pagination';
import { RepoCard } from './components/RepoCard';
import { RepoDrawer } from './components/RepoDrawer';
import { RepoListToolbar } from './components/RepoListToolbar';
import { RepoRow } from './components/RepoRow';
import { SiteFooter } from './components/SiteFooter';
import { EmptyView, ErrorView, HydratingListView, LoadingView } from './components/StatusViews';
import { exportReposAsCsv, filterAndSortRepos } from './data/searchEngine';
import { useCatalog } from './hooks/useCatalog';
import { useTheme } from './hooks/useTheme';
import { DEFAULT_FILTERS, entryParams, searchParams, useUrlFilters } from './hooks/useUrlFilters';
import { t } from './i18n/translations';
import type { FilterState, Lang, RepoRecord, ViewTab } from './types/catalog';

const APP_VERSION = __APP_VERSION__;
const EXPORT_LIMIT = 5000;

function triggerDownload(content: string, filename: string, mime: string) {
  const blob = new Blob([content], { type: mime });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  // Revoking in the same tick can cancel the download in Safari/Firefox.
  setTimeout(() => URL.revokeObjectURL(url), 30_000);
}

function AppContent() {
  const { dark, toggleTheme } = useTheme();
  const [lang, setLang] = useState<Lang>(() => {
    const ui = entryParams().get('ui');
    if (ui === 'en' || ui === 'zh') return ui;
    try {
      const saved = localStorage.getItem('obi_lang');
      if (saved === 'en' || saved === 'zh') return saved;
    } catch {
      // ignore storage errors
    }
    return 'zh';
  });
  const zh = lang === 'zh';
  const { filters, activeTab, setActiveTab, updateFilters, resetFilters,
    picked, setPicked, detail, setDetail, collection, setCollection } = useUrlFilters(lang);
  const defaultView = activeTab === 'catalog' && !detail && !searchParams(filters).size;
  // Only opt into a sample on a plain first visit. Leave the text field mounted if typing starts early.
  const sampleOnEntry = useRef(defaultView);
  const { catalog, changelog, loading, error, reload, previewing } = useCatalog(sampleOnEntry.current);
  const library = useLibrary(lang);
  const [mobileFiltersOpen, setMobileFiltersOpen] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);
  const focusPending = useRef(false);
  const inspect = (repo: RepoRecord) => setDetail(repo.fullName);
  const closeDetails = useCallback(() => setDetail(''), [setDetail]);
  const closeFilters = useCallback(() => setMobileFiltersOpen(false), []);
  const inspectedRepo = !previewing && detail ? catalog?.repoByNameLower.get(detail.toLowerCase()) ?? null : null;

  const navigate = useCallback((tab: ViewTab) => {
    setActiveTab(tab);
    window.scrollTo({ top: 0, behavior: 'instant' });
  }, [setActiveTab]);

  const openSearch = useCallback(() => {
    if (document.querySelector('dialog[open]')) return;
    focusPending.current = true;
    navigate('catalog');
    if (inputRef.current) {
      inputRef.current.focus({ preventScroll: true });
      focusPending.current = false;
    }
  }, [navigate]);
  useEffect(() => {
    if (focusPending.current && inputRef.current) {
      inputRef.current.focus({ preventScroll: true });
      focusPending.current = false;
    }
  }, [activeTab, catalog]);
  useEffect(() => {
    if (isModalOpen) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.isComposing || e.altKey || e.defaultPrevented || document.querySelector('dialog[open]')) return;
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        searchAnchorRef.current?.scrollIntoView({ behavior: 'smooth', block: 'center' });
        searchController.focus();
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [openSearch]);

  const [bilingualDesc, setBilingualDesc] = useState<boolean>(() => {
    try {
      const saved = localStorage.getItem('obi_bilingual');
      if (saved === '0') return false;
    } catch {
      // ignore
    }
    return true;
  });

  useEffect(() => {
    try {
      localStorage.setItem('obi_bilingual', bilingualDesc ? '1' : '0');
    } catch {
      // ignore
    }
  }, [bilingualDesc]);

  useEffect(() => {
    document.documentElement.lang = toBcp47(lang);
    try {
      localStorage.setItem('obi_lang', lang);
    } catch {
      // ignore
    }
  }, [lang]);

  const { q, domain, sub, platform, preset, lang: language, stars, freshness, hideArchived, source, license, sort } = filters;
  const deferredQ = useDeferredValue(q);
  const searching = deferredQ !== q;
  const filteredRepos = useMemo(() => {
    if (!catalog || activeTab !== 'catalog' || previewing) return [];
    return filterAndSortRepos(catalog, { ...DEFAULT_FILTERS, q: deferredQ, domain, sub, platform, preset,
      lang: language, stars, freshness, hideArchived, source, license, sort });
  }, [catalog, activeTab, previewing, deferredQ, domain, sub, platform, preset, language, stars,
    freshness, hideArchived, source, license, sort]);

  const displayTotalMatches =
    isHydratingFull && isDefaultLandingQuery && catalog
      ? catalog.meta.total_repos
      : filteredRepos.length;

  const totalPages = Math.max(1, Math.ceil(displayTotalMatches / filters.pageSize));
  const safePage = waitingForFullCatalog ? filters.page : Math.min(filters.page, totalPages);

  useEffect(() => {
    if (catalog && !previewing && !searching && activeTab === 'catalog' && filters.page > totalPages) {
      updateFilters({ page: totalPages }, false);
    }
  }, [catalog, previewing, searching, activeTab, filters.page, totalPages, updateFilters]);

  const pageSlice = useMemo(() => {
    if (waitingForFullCatalog) return [];
    const start = (safePage - 1) * filters.pageSize;
    return filteredRepos.slice(start, start + filters.pageSize);
  }, [filteredRepos, safePage, filters.pageSize, waitingForFullCatalog]);

  const handleExport = (repos: RepoRecord[], format: 'csv' | 'json', kind = 'selected') => {
    if (!catalog || previewing || searching || !repos.length) return;
    const filename = 'openbioindex-' + kind;
    if (format === 'csv') {
      triggerDownload(exportReposAsCsv(catalog, repos), filename + '.csv', 'text/csv;charset=utf-8');
      return;
    }
    const payload = repos.map((r) => ({
      full_name: r.fullName,
      platform: r.platformId,
      url: r.url,
      metric: r.metric,
      stars: r.metric === 'stars' ? r.stars : null,
      citations: r.metric === 'citations' ? r.stars : null,
      likes: r.metric === 'likes' ? r.stars : null,
      forks: r.forks,
      language: r.language,
      license: r.license,
      release_tag: r.releaseTag,
      install_cmd: r.installCmd,
      pushed_days_ago: r.pushedDays,
      description: r.desc,
      description_zh: catalog.descZhMap[r.fullNameLower] || '',
      primary_domain: catalog.domainIdByIdx[r.primaryDomIdx],
      sources: catalog.meta.sources.filter((_, i) => (r.srcMask & (1 << i)) !== 0),
      topics: r.topics,
    }));
    triggerDownload(JSON.stringify(payload, null, 2), filename + '.json', 'application/json');
  };

  const handleExportCsv = () => {
    if (!catalog) return;
    if (isHydratingFull) {
      setPendingExport('csv');
      return;
    }
    runExportCsv();
  };

  const handleExportJson = () => {
    if (!catalog) return;
    if (isHydratingFull) {
      setPendingExport('json');
      return;
    }
    runExportJson();
  };

  useEffect(() => {
    if (!pendingExport || isHydratingFull || !catalog) return;
    const kind = pendingExport;
    setPendingExport(null);
    if (kind === 'csv') {
      runExportCsv();
    } else {
      runExportJson();
    }
  }, [pendingExport, isHydratingFull, catalog, filteredRepos]);

  const handleJumpToRepo = (fullName: string) => {
    const found = catalog?.repoByNameLower.get(fullName.toLowerCase());
    if (found) {
      inspect(found);
    } else {
      setActiveTab('catalog');
      updateFilters({ q: fullName });
    }
  };

  const showResults = () => requestAnimationFrame(() => {
    document.getElementById('main-content')?.scrollIntoView({ block: 'start' });
  });
  const runSearch = (next: FilterState) => {
    setActiveTab('catalog');
    updateFilters(next);
    showResults();
  };
  const browse = () => navigate('catalog');
  const goHome = () => {
    setActiveTab('catalog');
    handleResetFilters();
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  return (
    <SelectionContext.Provider value={{ lang, library, picked, setPicked }}>
      <div className="relative min-h-screen flex flex-col overflow-x-clip">
        <Rails />
        <a
          href="#main-content"
          onClick={event => {
            const main = document.getElementById('main-content');
            if (!main) return;
            event.preventDefault();
            main.tabIndex = -1;
            main.focus();
            main.scrollIntoView({ block: 'start' });
          }}
          className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-50 focus:px-3 focus:py-2 focus:rounded-full focus:text-xs focus:font-semibold"
          style={{ backgroundColor: 'var(--accent-primary)', color: 'var(--accent-primary-fg)' }}
        >
          {t(lang, 'skipToContent')}
        </a>

        <Header
          saved={library.names.length}
          lang={lang}
          onToggleLang={() => setLang((l) => (l === 'zh' ? 'en' : 'zh'))}
          dark={dark}
          onToggleTheme={toggleTheme}
          activeTab={activeTab}
          onChangeTab={navigate}
          onHome={goHome}
          onOpenSearch={openSearch}
        />

        {loading && (
          <main id="main-content" className="relative flex-1">
            <LoadingView lang={lang} />
          </main>
        )}
        {!loading && error && (
          <main id="main-content" className="relative flex-1">
            <ErrorView lang={lang} message={error} onRetry={reload} />
          </main>
        )}

        {!loading && !error && catalog && (
          <>
            {library.temporary && <p className="notice" role="status">
              {zh ? '浏览器存储不可用，收藏和笔记只能在本页临时保留。' : 'Browser storage unavailable. Changes last only until this page closes.'}
            </p>}
            {!previewing && detail && !inspectedRepo && <div className="notice" role="status">
              {zh ? '该工具未在本期索引中找到。' : 'Tool missing from the current snapshot.'}
              <button type="button" className="action" onClick={closeDetails}>{t(lang, 'close')}</button>
            </div>}
            {activeTab === 'catalog' && <>
              <Hero lang={lang} meta={catalog.meta} platforms={catalog.platforms}
                query={filters.q} inputRef={inputRef} onQueryChange={q => updateFilters({ q })}
                onRun={q => runSearch({ ...DEFAULT_FILTERS, q })} onSubmit={showResults}
                onOpenSet={id => { setCollection(id); navigate('collections'); }} />
              <Divider />
            </>}

            {previewing && (
              <main id="main-content" className="feature-view" aria-busy="true">
                <p className="notice" role="status">{defaultView
                  ? (zh ? '精选预览 · 正在加载完整目录…' : 'Preview · Loading the complete catalog…')
                  : (zh ? '正在加载完整目录…' : 'Loading the complete catalog…')}</p>
                {defaultView && catalog.repos.slice(0, 5).map(repo => (
                  <div key={repo.id} className="selection-row"><div>
                    <button type="button" className="project-name" onClick={() => inspect(repo)}>{repo.fullName}</button>
                    <p className="section-copy">{(zh && catalog.descZhMap[repo.fullNameLower]) || repo.desc}</p>
                  </div></div>
                ))}
              </main>
            )}
            {!previewing && activeTab === 'catalog' && (
              <>
                <DomainAtlas
                  domains={catalog.meta.domains}
                  totalRepos={catalog.meta.total_repos}
                  selectedDomain={filters.domain}
                  selectedSub={filters.sub}
                  lang={lang}
                  onSelectDomain={(domId) => updateFilters({ domain: domId, sub: '' })}
                  onSelectSub={(subId) => updateFilters({ sub: subId })}
                />

                <main
                  id="main-content"
                  className="relative max-w-[1360px] w-full mx-auto px-4 sm:px-8 py-6 flex gap-8 flex-1 min-w-0"
                >
                  <FilterSidebar
                    meta={catalog.meta}
                    platforms={catalog.platforms}
                    filters={filters}
                    lang={lang}
                    version={APP_VERSION}
                    onUpdate={(patch) => updateFilters(patch)}
                    onReset={resetFilters}
                    mobileOpen={mobileFiltersOpen}
                    onCloseMobile={closeFilters}
                  />

                  <div className="flex-1 min-w-0">
                    <div className="section-line result-tools">
                      <h2 className="font-semibold">{zh ? '工具列表' : 'Tools'}</h2>
                      <SearchActions filters={filters} />
                    </div>
                    <RepoListToolbar
                      busy={searching}
                      totalMatches={filteredRepos.length}
                      exportLimit={EXPORT_LIMIT}
                      filters={filters}
                      catalog={catalog}
                      lang={lang}
                      bilingualDesc={bilingualDesc}
                      onToggleBilingualDesc={() => setBilingualDesc((v) => !v)}
                      mobileFiltersOpen={mobileFiltersOpen}
                      onUpdate={(patch, reset = true) => updateFilters(patch, reset)}
                      onOpenMobileFilters={() => setMobileFiltersOpen(true)}
                      onExportCsv={() => handleExport(filteredRepos.slice(0, EXPORT_LIMIT), 'csv', 'filtered')}
                      onExportJson={() => handleExport(filteredRepos.slice(0, EXPORT_LIMIT), 'json', 'filtered')}
                    />

                    {pageSlice.length === 0 ? (
                      <EmptyView lang={lang} onReset={resetFilters} />
                    ) : filters.viewMode === 'list' ? (
                      <div className="space-y-3">
                        {pageSlice.map((repo) => (
                          <RepoRow
                            key={repo.id}
                            repo={repo}
                            catalog={catalog}
                            lang={lang}
                            bilingualDesc={bilingualDesc}
                            query={deferredQ}
                            onInspect={inspect}
                            onSelectDomain={(domId) => updateFilters({ domain: domId, sub: '' })}
                            onSelectPlatform={(platformId) => updateFilters({ platform: platformId })}
                          />
                        ))}
                      </div>
                    ) : (
                      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-3">
                        {pageSlice.map((repo) => (
                          <RepoCard
                            key={repo.id}
                            repo={repo}
                            catalog={catalog}
                            lang={lang}
                            bilingualDesc={bilingualDesc}
                            query={deferredQ}
                            onInspect={inspect}
                            onSelectDomain={(domId) => updateFilters({ domain: domId, sub: '' })}
                            onSelectPlatform={(platformId) => updateFilters({ platform: platformId })}
                          />
                        ))}
                      </div>
                    )}

                    <Pagination
                      page={safePage}
                      pageSize={filters.pageSize}
                      totalItems={filteredRepos.length}
                      lang={lang}
                      onPageChange={(page) => {
                        updateFilters({ page }, false);
                        document.getElementById('main-content')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
                      }}
                      onPageSizeChange={(pageSize) => updateFilters({ pageSize })}
                    />
                  </div>
                </main>
              </>
            )}

            {!previewing && activeTab === 'collections' && <main id="main-content" className="feature-view">
              <Collections catalog={catalog} collection={collection} onSelect={setCollection}
                onCompare={() => navigate('compare')} onInspect={inspect} />
            </main>}
            {!previewing && activeTab === 'library' && <main id="main-content" className="feature-view">
              <LibraryView catalog={catalog} onInspect={inspect} onRun={runSearch} onExport={handleExport} onBrowse={browse} />
            </main>}
            {!previewing && activeTab === 'compare' && <main id="main-content" className="feature-view">
              <CompareView catalog={catalog} onInspect={inspect} onBrowse={browse} onExport={handleExport} />
            </main>}
            {!previewing && activeTab !== 'compare' && <CompareBar onOpen={() => navigate('compare')} />}

            {!previewing && activeTab === 'weekly' && (
              <main id="main-content" className="relative flex-1 min-w-0">
                <WeeklyView
                  changelog={changelog}
                  catalog={catalog}
                  lang={lang}
                  bilingualDesc={bilingualDesc}
                  onJumpToRepo={handleJumpToRepo}
                />
              </main>
            )}

            {!previewing && activeTab === 'insights' && (
              <main id="main-content" className="relative flex-1 min-w-0">
                <InsightsView
                  catalog={catalog}
                  lang={lang}
                  onFilterPlatform={(platform) => {
                    setActiveTab('catalog');
                    updateFilters({ platform });
                  }}
                  onFilterDomain={(domain) => {
                    setActiveTab('catalog');
                    updateFilters({ domain, sub: '' });
                  }}
                  onFilterLang={(langName) => {
                    setActiveTab('catalog');
                    updateFilters({ lang: langName });
                  }}
                  onFilterSource={(source) => {
                    setActiveTab('catalog');
                    updateFilters({ source });
                  }}
                  onFilterLicense={(license) => {
                    setActiveTab('catalog');
                    updateFilters({ license });
                  }}
                />
              </main>
            )}

            <RepoDrawer
              repo={inspectedRepo}
              catalog={catalog}
              lang={lang}
              onClose={closeDetails}
              onInspect={inspect}
              onSelectDomain={(domId) => {
                setActiveTab('catalog');
                updateFilters({ domain: domId, sub: '' });
              }}
              onSelectPlatform={(platformId) => {
                setActiveTab('catalog');
                updateFilters({ platform: platformId });
              }}
            />
          </>
        )}

        <SiteFooter
          lang={lang}
          version={APP_VERSION}
          meta={catalog?.meta ?? null}
          onChangeTab={navigate}
          onToggleLang={() => setLang((l) => (l === 'zh' ? 'en' : 'zh'))}
        />
      </div>
    </SelectionContext.Provider>
  );
}

export function App() {
  return (
    <LiveAnnouncerProvider>
      <AppContent />
    </LiveAnnouncerProvider>
  );
}

export default App;
