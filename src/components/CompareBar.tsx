import { Columns2, X } from 'lucide-react';
import { MAX_COMPARE } from '../data/library';
import { useSelection } from './ToolActions';

export function CompareBar({ onOpen }: { onOpen: () => void }) {
  const { picked, setPicked, lang } = useSelection();
  const zh = lang === 'zh';
  if (!picked.length) return null;
  return (
    <aside aria-label={zh ? '对比栏' : 'Comparison tray'} className="compare-bar">
      <button type="button" className="action primary" onClick={onOpen}>
        <Columns2 size={16} aria-hidden />
        <span aria-live="polite">{zh ? '查看对比' : 'Compare'} · {picked.length}/{MAX_COMPARE}</span>
      </button>
      <button type="button" className="action" onClick={() => setPicked([])}>
        <X size={14} aria-hidden />{zh ? '清空' : 'Clear'}
      </button>
    </aside>
  );
}
