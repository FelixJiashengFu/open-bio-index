import {
  Activity,
  BookOpen,
  Box,
  Bug,
  Dna,
  FlaskConical,
  GitBranch,
  Grid,
  HeartPulse,
  Leaf,
  Microscope,
  Network,
  Pill,
  Sparkles,
  Workflow,
} from 'lucide-react';

const ICON_MAP: Record<
  string,
  React.ComponentType<{ className?: string; 'aria-hidden'?: boolean | 'true' | 'false' }>
> = {
  Dna,
  Activity,
  Grid,
  FlaskConical,
  Box,
  GitBranch,
  Bug,
  Leaf,
  Network,
  HeartPulse,
  Microscope,
  Sparkles,
  Workflow,
  BookOpen,
  Pill,
};

export function DomainIcon({ name, className = 'w-4 h-4' }: { name: string; className?: string }) {
  const Icon = ICON_MAP[name] || Dna;
  return <Icon className={className} aria-hidden="true" />;
}
