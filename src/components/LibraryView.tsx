import { Bookmark, BookmarkCheck, Trash2, Search } from 'lucide-react';
import { resolveNames } from '../data/library';
import type { LoadedCatalog } from '../data/loadCatalog';
import type { FilterState, RepoRecord } from '../types/catalog';
import { readRoute, searchParams } from '../hooks/useUrlFilters';
import { Share, ToolActions, useSelection } from './ToolActions';

export function SearchActions({ filters }: { filters: FilterState }) {
  const { lang, library } = useSelection();
  const zh = lang === 'zh';
  const params = searchParams(filters);
  const key = searchParams({ ...filters, page: 1 }).toString();
  const saved = library.searches.includes(key);
  const Icon = saved ? BookmarkCheck : Bookmark;
  return (
    <div className="tool-actions">
      {key && <button type="button" className="action" aria-pressed={saved} onClick={() => library.toggleSearch(key)}>
        <Icon size={15} aria-hidden />
        {saved ? (zh ? '已保存搜索' : 'Search saved') : (zh ? '保存搜索' : 'Save search')}
      </button>}
      <Share params={params} />
    </div>
  );
}

interface Props {
  catalog: LoadedCatalog;
  onInspect: (repo: RepoRecord) => void;
  onRun: (filters: FilterState) => void;
  onExport: (repos: RepoRecord[], format: 'csv' | 'json') => void;
  onBrowse: () => void;
}

export function LibraryView({ catalog, onInspect, onRun, onExport, onBrowse }: Props) {
  const { lang, library } = useSelection();
  const zh = lang === 'zh';
  const { names, searches, toggleSaved, editNote, notes } = library;
  const tools = resolveNames(names, catalog.repoByNameLower);
  return (
    <>
      <div className="view-heading">
        <h1>{zh ? '我的收藏' : 'Saved'}</h1>
        <p>{zh ? '收藏、笔记和搜索条件仅保存在当前浏览器里。复制链接和导出工具时不会包含笔记。'
          : 'Bookmarks, notes and searches stay in this browser. Links and tool exports omit your notes.'}</p>
      </div>
      <section className="saved-searches">
        <h2>{zh ? '保存的搜索' : 'Saved searches'} · {searches.length}</h2>
        {searches.length === 0 && <p className="section-copy">{zh ? '输入关键词或筛选后，点击结果上方的「保存搜索」。'
          : 'Enter a query or apply a filter, then choose Save search above the results.'}</p>}
        {searches.map(key => {
          const params = new URLSearchParams(key);
          const label = [...params].map(([field, value]) => field === 'q' ? value : field + '=' + value).join(' · ');
          return <div className="saved-query" key={key}>
            <button type="button" className="project-name" onClick={() => onRun(readRoute(params).filters)}>
              <Search size={15} aria-hidden /> {label}
            </button>
            <button type="button" className="action" aria-label={(zh ? '删除搜索 ' : 'Remove search ') + label} onClick={() => library.toggleSearch(key)}>
              <Trash2 size={15} aria-hidden />
            </button>
          </div>;
        })}
      </section>
      <section>
        <div className="section-line">
          <h2>{zh ? '收藏的工具' : 'Bookmarked tools'} · {names.length}</h2>
          {tools.length > 0 && <div className="tool-actions">
            <button className="action" type="button" onClick={() => onExport(tools, 'csv')}>{zh ? '收藏导出 CSV' : 'Export CSV'}</button>
            <button className="action" type="button" onClick={() => onExport(tools, 'json')}>{zh ? '收藏导出 JSON' : 'Export JSON'}</button>
          </div>}
        </div>
        {!names.length && <div className="empty-library">
          <p>{zh ? '在工具列表或详情中点击「收藏」，即可在这里写下使用笔记。' : 'Save a tool in the catalog or details to add a personal note here.'}</p>
          <button type="button" className="action primary" onClick={onBrowse}>{zh ? '浏览工具库' : 'Browse catalog'}</button>
        </div>}
        {names.map(name => {
          const repo = catalog.repoByNameLower.get(name);
          return (
            <article key={name} className="selection-row">
              <div className="grow min-w-0">
                {repo ? <>
                  <button type="button" className="project-name" onClick={() => onInspect(repo)}>{repo.fullName}</button>
                  <p className="meta-line">{[zh ? repo.platformNameZh : repo.platformNameEn, repo.language, repo.license].filter(Boolean).join(' · ')}</p>
                </> : <p>{name} · {zh ? '本期未收录' : 'Unavailable in this snapshot'}</p>}
                <textarea rows={2} value={notes[name] ?? ''} maxLength={1000} className="note"
                  aria-label={(zh ? '笔记 ' : 'Note for ') + name} placeholder={zh ? '添加私人笔记…' : 'Add a private note…'}
                  onChange={e => editNote(name, e.target.value)} />
              </div>
              {repo ? <ToolActions repo={repo} /> : <button className="action" type="button" onClick={() => toggleSaved(name)}>{zh ? '移除' : 'Remove'}</button>}
            </article>
          );
        })}
      </section>
    </>
  );
}
