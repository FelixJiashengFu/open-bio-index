import { useRef } from 'react';
import { CircleHelp, X } from 'lucide-react';
import type { Lang } from '../types/catalog';

const syntax = [
  ['"species distribution"', '精确短语，不扩展同义词', 'Exact phrase, no synonyms'],
  ['name:gbif', '名称包含指定文字', 'Contains text in the name'],
  ['topic:visualization', '完整的项目标签', 'Exact topic tag'],
  ['lang:python license:mit', '组合语言和许可条件', 'Language and license together'],
  ['platform:github -lang:java', '选择平台，排除一种语言', 'Platform, excluding one language'],
  ['source:biotools', '指定收录来源', 'Discovery channel ID'],
  ['has:release has:license', '有版本标记和许可信息', 'Has a version tag and license data'],
  ['has:zh', '已收录中文简介', 'Has a curated Chinese summary'],
  ['has:homepage -has:install', '有主页，缺少安装命令', 'Lists a homepage, no install command'],
];

export function SearchGuide({ lang, onRun }: { lang: Lang; onRun: (q: string) => void }) {
  const dialog = useRef<HTMLDialogElement>(null);
  const zh = lang === 'zh';
  const title = zh ? '搜索语法' : 'Search syntax';
  return (
    <>
      <button type="button" className="syntax-link" onClick={() => dialog.current?.showModal()}>
        <CircleHelp size={14} aria-hidden />{title}
      </button>
      <dialog ref={dialog} className="syntax-dialog" aria-labelledby="syntax-title">
        <div className="flex items-center justify-between">
          <h2 className="text-xl font-semibold" id="syntax-title">{title}</h2>
          <button className="action" type="button" onClick={() => dialog.current?.close()} aria-label={zh ? '关闭' : 'Close'}><X size={18} /></button>
        </div>
        <p className="my-3 text-sm">{zh ? '空格表示同时满足，减号表示排除。点选一行，用示例替换当前筛选。' : 'Spaces combine terms. A minus excludes a term. Choose a row to replace the current filters.'}</p>
        {syntax.map(([q, cn, en]) => (
          <button className="syntax-line" type="button" key={q} onClick={() => { dialog.current?.close(); onRun(q); }}>
            <code>{q}</code><span>{zh ? cn : en}</span>
          </button>
        ))}
      </dialog>
    </>
  );
}
