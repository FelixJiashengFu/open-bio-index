import { ArrowRight, Columns2 } from 'lucide-react';
import { useMemo, useRef } from 'react';
import groups from '../data/collections.json';
import type { LoadedCatalog } from '../data/loadCatalog';
import { MAX_COMPARE, resolveNames } from '../data/library';
import { useResolvedRepos } from '../hooks/useResolvedRepos';
import type { RepoRecord } from '../types/catalog';
import { Share, ToolActions, useSelection } from './ToolActions';

interface Props {
  catalog: LoadedCatalog;
  collection: string;
  onSelect: (id: string) => void;
  onInspect: (repo: RepoRecord) => void;
  onCompare: () => void;
}

export function Collections({ catalog, collection, onSelect, onInspect, onCompare }: Props) {
  const { lang, setPicked, picked } = useSelection();
  const heading = useRef<HTMLHeadingElement>(null);
  const zh = lang === 'zh';
  const group = groups.find(g => g.id === collection) ?? groups[0];
  const itemNames = useMemo(() => group.items.map(item => item.name), [group]);
  const { map: resolvedMap, loading: resolving } = useResolvedRepos(catalog, itemNames);
  const tools = resolveNames(itemNames, resolvedMap);
  const select = (id: string) => {
    onSelect(id);
    requestAnimationFrame(() => heading.current?.focus({ preventScroll: true }));
  };
  function compare() {
    const names = tools.slice(0, MAX_COMPARE).map(r => r.fullNameLower);
    if (picked.some(name => !names.includes(name)) && !window.confirm(zh
      ? '用本专题的工具替换当前对比列表？' : 'Replace the current comparison with this collection?')) return;
    setPicked(names);
    onCompare();
  }
  return (
    <>
      <div className="view-heading">
        <h1>{zh ? '精选专题' : 'Collections'}</h1>
        <p>{zh ? '按用途挑选软件，查看每个工具适合做什么。' : 'Explore tools by task and see where each one fits.'}</p>
      </div>
      <div className="collection-layout">
        <div>
          <select className="collection-select" aria-label={zh ? '选择专题' : 'Choose a collection'} value={group.id}
            onChange={e => select(e.target.value)}>
            {groups.map(g => <option key={g.id} value={g.id}>{g[lang]}</option>)}
          </select>
          <nav className="collection-nav" aria-label={zh ? '专题目录' : 'Collections'}>
            {groups.map((g, i) =>
              <button key={g.id} aria-current={group.id === g.id ? 'true' : undefined} type="button" onClick={() => select(g.id)}>
                <span>{String(i + 1).padStart(2, '0')}</span>{g[lang]}
              </button>)}
          </nav>
        </div>
        <section className="min-w-0" aria-labelledby="set-title">
          <div className="section-line">
            <h2 id="set-title" className="font-display text-2xl" tabIndex={-1} ref={heading}>{group[lang]}</h2>
            <div className="tool-actions">
              <Share params={new URLSearchParams({ tab: 'collections', set: group.id })} />
              <button className="action primary" type="button" disabled={tools.length < 2} onClick={compare}>
                <Columns2 size={15} aria-hidden />{zh ? '对比本组' : 'Compare set'}
              </button>
            </div>
          </div>
          <p className="section-copy">{zh ? group.descriptionZh : group.descriptionEn}</p>
          {tools.map(repo => {
            const item = group.items.find(entry => entry.name.toLowerCase() === repo.fullNameLower)!;
            return (
              <article className="selection-row" key={repo.fullName}>
                <div>
                  <button type="button" className="project-name" onClick={() => onInspect(repo)}>
                    {repo.fullName} <ArrowRight size={15} aria-hidden />
                  </button>
                  <p className="mt-1 text-sm leading-6">{item[lang]}</p>
                  <p className="meta-line">{[zh ? repo.platformNameZh : repo.platformNameEn, repo.language, repo.license].filter(Boolean).join(' · ')}</p>
                </div>
                <ToolActions repo={repo} />
              </article>
            );
          })}
          {!resolving && tools.length < group.items.length && <p role="status">{zh ? '本期索引缺少部分条目。' : 'Some tools are missing from this snapshot.'}</p>}
        </section>
      </div>
    </>
  );
}
