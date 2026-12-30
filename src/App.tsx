import { Suspense, useCallback, useDeferredValue, useEffect, useMemo, useRef, useState } from 'react';
import { SelectionContext } from './components/ToolActions';
import { SearchActions } from './components/SearchActions';
import { CompareBar } from './components/CompareBar';
import { useLibrary } from './hooks/useLibrary';
import { DomainAtlas } from './components/DomainAtlas';
import { FilterSidebar } from './components/FilterSidebar';
import { Divider, Rails } from './components/Frame';
import { Header } from './components/Header';
import { Hero } from './components/Hero';
import { lazyWithRetry } from './components/lazyWithRetry';
import { Pagination } from './components/Pagination';
import { PanelErrorBoundary } from './components/PanelErrorBoundary';
import { RepoCard } from './components/RepoCard';
import { RepoListToolbar } from './components/RepoListToolbar';
import { RepoRow } from './components/RepoRow';
import { SiteFooter } from './components/SiteFooter';
import { EmptyView, ErrorView, HydratingListView, LoadingView } from './components/StatusViews';
import { exportReposAsCsv, filterAndSortRepos } from './data/searchEngine';
import { useCatalog } from './hooks/useCatalog';
import { useTheme } from './hooks/useTheme';
import { DEFAULT_FILTERS, entryParams, searchParams, useUrlFilters } from './hooks/useUrlFilters';
import { LiveAnnouncerProvider, useLiveAnnouncer } from './components/LiveAnnouncer';
import { safeHttpUrl } from './data/safeUrl';
import { t, toBcp47 } from './i18n/translations';
import type { FilterState, Lang, RepoRecord, ViewTab } from './types/catalog';

const APP_VERSION = __APP_VERSION__;
const EXPORT_LIMIT = 5000;

const Collections = lazyWithRetry(() => import('./components/Collections').then((m) => m.Collections));
const LibraryView = lazyWithRetry(() => import('./components/LibraryView').then((m) => m.LibraryView));
const CompareView = lazyWithRetry(() => import('./components/CompareView').then((m) => m.CompareView));
const WeeklyView = lazyWithRetry(() => import('./components/WeeklyView').then((m) => m.WeeklyView));
const InsightsView = lazyWithRetry(() => import('./components/InsightsView').then((m) => m.InsightsView));
const RepoDrawer = lazyWithRetry(() => import('./components/RepoDrawer').then((m) => m.RepoDrawer));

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
  const { announce } = useLiveAnnouncer();
  const [retrying, setRetrying] = useState(false);
  const [resetVersion, setResetVersion] = useState(0);
  const [pendingExport, setPendingExport] = useState<{ format: 'csv' | 'json'; filters: FilterState } | null>(null);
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
  const defaultView = activeTab === 'catalog' && !searchParams(filters).size;
  const reset = () => {
    setResetVersion(v => v + 1);
    resetFilters();
  };
  // Only opt into a sample on a plain first visit. Leave the text field mounted if typing starts early.
  const sampleOnEntry = useRef(defaultView && !detail);
  const { catalog, changelog, changelogLoading, loading, error, reload, previewing } = useCatalog(
    sampleOnEntry.current,
    activeTab === 'weekly',
  );
  const library = useLibrary(lang);
  const [mobileFiltersOpen, setMobileFiltersOpen] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);
  const focusPending = useRef(false);
  const inspect = (repo: RepoRecord) => setDetail(repo.fullName);
  const closeDetails = useCallback(() => setDetail(''), [setDetail]);
  const closeFilters = useCallback(() => setMobileFiltersOpen(false), []);
  const inspectedRepo = detail ? catalog?.repoByNameLower.get(detail.toLowerCase()) ?? null : null;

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
    const onKey = (e: KeyboardEvent) => {
      if (e.isComposing || e.altKey || e.defaultPrevented || document.querySelector('dialog[open]')) return;
      const el = document.activeElement;
      if (el instanceof HTMLElement && (el.isContentEditable || el.matches('input,textarea,select'))) return;
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        openSearch();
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
  const waitingForFull = previewing && !defaultView;
  const filteredRepos = useMemo(() => {
    if (!catalog || activeTab !== 'catalog' || waitingForFull) return [];
    return filterAndSortRepos(catalog, { ...DEFAULT_FILTERS, q: deferredQ, domain, sub, platform, preset,
      lang: language, stars, freshness, hideArchived, source, license, sort });
  }, [catalog, activeTab, waitingForFull, deferredQ, domain, sub, platform, preset, language, stars,
    freshness, hideArchived, source, license, sort]);

  const totalPages = Math.max(1, Math.ceil(filteredRepos.length / filters.pageSize));
  const safePage = Math.min(filters.page, totalPages);

  useEffect(() => {
    if (catalog && !previewing && !searching && activeTab === 'catalog' && filters.page > totalPages) {
      updateFilters({ page: totalPages }, false);
    }
  }, [catalog, previewing, searching, activeTab, filters.page, totalPages, updateFilters]);

  const pageSlice = useMemo(() => {
    const start = (safePage - 1) * filters.pageSize;
    return filteredRepos.slice(start, start + filters.pageSize);
  }, [filteredRepos, safePage, filters.pageSize]);

  const handleExport = (repos: RepoRecord[], format: 'csv' | 'json', kind = 'selected') => {
    if (!catalog || previewing || searching || !repos.length) return;
    const total = kind === 'filtered' ? filteredRepos.length : repos.length;
    const fields = { format: format.toUpperCase(), count: repos.length, total, limit: EXPORT_LIMIT };
    const report = () => announce(t(lang, total > repos.length ? 'exportCompletedCapped' : 'exportCompleted', fields));
    const filename = 'openbioindex-' + kind;
    if (format === 'csv') {
      triggerDownload(exportReposAsCsv(catalog, repos), filename + '.csv', 'text/csv;charset=utf-8');
      report();
      return;
    }
    const payload = repos.map((r) => ({
      full_name: r.fullName,
      platform: r.platformId,
      url: safeHttpUrl(r.url),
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
    report();
  };

  // Queue only the exact selection requested while the full snapshot is downloading.
  const exportMatches = (format: 'csv' | 'json') => {
    if (previewing) {
      setPendingExport({ format, filters });
      announce(zh ? '完整目录载入后将自动导出。' : 'Export queued until the full catalog loads.');
    } else {
      handleExport(filteredRepos.slice(0, EXPORT_LIMIT), format, 'filtered');
    }
  };

  useEffect(() => {
    if (!pendingExport) return;
    if (pendingExport.filters !== filters || activeTab !== 'catalog' || error) {
      setPendingExport(null);
    } else if (catalog && !previewing && !searching) {
      setPendingExport(null);
      if (filteredRepos.length) handleExport(filteredRepos.slice(0, EXPORT_LIMIT), pendingExport.format, 'filtered');
      else announce(t(lang, 'emptyTitle'));
    }
  }, [pendingExport, filters, activeTab, error, catalog, previewing, searching, filteredRepos]);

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
    setResetVersion(v => v + 1);
    updateFilters(next);
    showResults();
  };
  const browse = () => navigate('catalog');
  const goHome = () => {
    setActiveTab('catalog');
    reset();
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
          <main id="main-content" tabIndex={-1} className="relative flex-1">
            <LoadingView lang={lang} announceOnMount={retrying} />
          </main>
        )}
        {!loading && error && (
          <main id="main-content" tabIndex={-1} className="relative flex-1">
            <ErrorView lang={lang} message={error} onRetry={() => { setRetrying(true); reload(); }} />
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
                query={filters.q} resetVersion={resetVersion} inputRef={inputRef} onQueryChange={q => updateFilters({ q })}
                onRun={q => runSearch({ ...DEFAULT_FILTERS, q })} onSubmit={showResults}
                onOpenSet={id => { setCollection(id); navigate('collections'); }} />
              <Divider />
            </>}

            {previewing && activeTab !== 'catalog' && (
              <main id="main-content" tabIndex={-1} className="feature-view" aria-busy="true">
                <LoadingView lang={lang} />
              </main>
            )}
            {activeTab === 'catalog' && (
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

                <div
                  className="relative max-w-[1360px] w-full mx-auto px-4 sm:px-8 py-6 flex gap-8 flex-1 min-w-0"
                >
                  <FilterSidebar
                    meta={catalog.meta}
                    platforms={catalog.platforms}
                    filters={filters}
                    lang={lang}
                    version={APP_VERSION}
                    onUpdate={(patch) => updateFilters(patch)}
                    onReset={reset}
                    mobileOpen={mobileFiltersOpen}
                    onCloseMobile={closeFilters}
                  />

                  <main id="main-content" tabIndex={-1} className="flex-1 min-w-0">
                    <div className="section-line result-tools">
                      <h2 className="font-semibold">{t(lang, 'catalogResults')}</h2>
                      <SearchActions filters={filters} />
                    </div>
                    <RepoListToolbar
                      busy={searching}
                      isHydratingCount={previewing}
                      exportPending={!!pendingExport}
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
                      onExportCsv={() => exportMatches('csv')}
                      onExportJson={() => exportMatches('json')}
                    />

                    {previewing && defaultView && (
                      <p role="status" className="notice mb-3">{zh ? '首屏预览 · 正在加载完整目录…' : 'Preview · Loading the full catalog…'}</p>
                    )}
                    {waitingForFull ? <HydratingListView lang={lang} /> : pageSlice.length === 0 ? (
                      <EmptyView lang={lang} onReset={reset} />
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

                    {!previewing && <Pagination
                      page={safePage}
                      pageSize={filters.pageSize}
                      totalItems={filteredRepos.length}
                      lang={lang}
                      onPageChange={(page) => {
                        updateFilters({ page }, false);
                        document.getElementById('main-content')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
                      }}
                      onPageSizeChange={(pageSize) => updateFilters({ pageSize })}
                    />}
                  </main>
                </div>
              </>
            )}

            {!previewing && activeTab === 'collections' && <main id="main-content" tabIndex={-1} className="feature-view">
              <PanelErrorBoundary lang={lang} resetKey={activeTab}>
                <Suspense fallback={<LoadingView lang={lang} />}>
                  <Collections catalog={catalog} collection={collection} onSelect={setCollection}
                    onCompare={() => navigate('compare')} onInspect={inspect} />
                </Suspense>
              </PanelErrorBoundary>
            </main>}
            {!previewing && activeTab === 'library' && <main id="main-content" tabIndex={-1} className="feature-view">
              <PanelErrorBoundary lang={lang} resetKey={activeTab}>
                <Suspense fallback={<LoadingView lang={lang} />}>
                  <LibraryView catalog={catalog} onInspect={inspect} onRun={runSearch} onExport={handleExport} onBrowse={browse} />
                </Suspense>
              </PanelErrorBoundary>
            </main>}
            {!previewing && activeTab === 'compare' && <main id="main-content" tabIndex={-1} className="feature-view">
              <PanelErrorBoundary lang={lang} resetKey={activeTab}>
                <Suspense fallback={<LoadingView lang={lang} />}>
                  <CompareView catalog={catalog} onInspect={inspect} onBrowse={browse} onExport={handleExport} />
                </Suspense>
              </PanelErrorBoundary>
            </main>}
            {!previewing && activeTab !== 'compare' && <CompareBar onOpen={() => navigate('compare')} />}

            {!previewing && activeTab === 'weekly' && (
              <main id="main-content" tabIndex={-1} className="relative flex-1 min-w-0">
                <PanelErrorBoundary lang={lang} resetKey={activeTab}>
                  <Suspense fallback={<LoadingView lang={lang} />}>
                    <WeeklyView
                      changelog={changelog}
                      loading={changelogLoading}
                      catalog={catalog}
                      lang={lang}
                      bilingualDesc={bilingualDesc}
                      onJumpToRepo={handleJumpToRepo}
                    />
                  </Suspense>
                </PanelErrorBoundary>
              </main>
            )}

            {!previewing && activeTab === 'insights' && (
              <main id="main-content" tabIndex={-1} className="relative flex-1 min-w-0">
                <PanelErrorBoundary lang={lang} resetKey={activeTab}>
                  <Suspense fallback={<LoadingView lang={lang} />}>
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
                  </Suspense>
                </PanelErrorBoundary>
              </main>
            )}

            {inspectedRepo && (
              <PanelErrorBoundary scope="overlay" lang={lang} resetKey={inspectedRepo.id} onReset={closeDetails}>
                <Suspense fallback={null}>
                  <RepoDrawer
                    repo={inspectedRepo}
                    isHydratingFull={previewing}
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
                </Suspense>
              </PanelErrorBoundary>
            )}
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
  return <LiveAnnouncerProvider><AppContent /></LiveAnnouncerProvider>;
}

export default App;
