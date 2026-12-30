import { Bookmark, BookmarkCheck } from 'lucide-react';
import { searchParams } from '../hooks/useUrlFilters';
import type { FilterState } from '../types/catalog';
import { Share, useSelection } from './ToolActions';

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
