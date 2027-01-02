import { ToolActions, Share } from './ToolActions';
import { useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react';
import { ArrowUpRight, Check, Copy, ExternalLink, Terminal, X } from 'lucide-react';
import { modalPortal, useModalDialog } from '../hooks/useModalDialog';
import { MetricCounter, metricLabel } from './MetricValue';
import type { LoadedCatalog } from '../data/loadCatalog';
import { GlassButton } from '@/components/liquid-glass/glass-button';
import { safeGitCloneUrl, safeHttpUrl, safeInstallCmd } from '../data/safeUrl';
import { findSimilarRepos } from '../data/searchEngine';
import { SOURCE_LABELS, t } from '../i18n/translations';
import type { Lang, RepoRecord } from '../types/catalog';
import { BilingualDescription } from './BilingualDescription';
import { PlatformBadge } from './PlatformBadge';
import { RepoName } from './RepoRow';
import { LiveAnnouncerProvider, useLiveAnnouncer } from './LiveAnnouncer';

interface RepoDrawerProps {
  repo: RepoRecord | null;
  catalog: LoadedCatalog;
  lang: Lang;
  isHydratingFull?: boolean;
  onClose: () => void;
  onInspect: (repo: RepoRecord) => void;
  onSelectDomain: (domId: string) => void;
  onSelectPlatform?: (platformId: string) => void;
}

export function RepoDrawer({
  repo,
  catalog,
  lang,
  isHydratingFull = false,
  onClose,
  onInspect,
  onSelectDomain,
  onSelectPlatform,
}: RepoDrawerProps) {
  const closeBtnRef = useRef<HTMLButtonElement>(null);
  const panelRef = useRef<HTMLDivElement>(null);
  const dialog = useModalDialog(repo !== null, onClose);

  useLayoutEffect(() => {
    if (!repo) return;
    panelRef.current?.scrollTo({ top: 0 });
    closeBtnRef.current?.focus({ preventScroll: true });
  }, [repo?.fullName]);

  const [workerSimilar, setWorkerSimilar] = useState<{
    catalog: LoadedCatalog;
    fullNameLower: string;
    repos: RepoRecord[];
  } | null>(null);

  useEffect(() => {
    if (!repo || isHydratingFull || !catalog.workerClient) return;
    let cancelled = false;
    const targetName = repo.fullNameLower;
    catalog.workerClient
      .findSimilar(targetName, 6)
      .then((repos) => {
        if (!cancelled) {
          setWorkerSimilar({ catalog, fullNameLower: targetName, repos });
        }
      })
      .catch(() => {
        if (!cancelled) {
          setWorkerSimilar({ catalog, fullNameLower: targetName, repos: [] });
        }
      });
    return () => {
      cancelled = true;
    };
  }, [catalog, repo, isHydratingFull]);

  const similar = useMemo(() => {
    if (!repo || isHydratingFull) return [];
    if (catalog.workerClient) {
      return workerSimilar &&
        workerSimilar.catalog === catalog &&
        workerSimilar.fullNameLower === repo.fullNameLower
        ? workerSimilar.repos
        : [];
    }
    return findSimilarRepos(catalog, repo, 6);
  }, [catalog, repo, isHydratingFull, workerSimilar]);

  if (!repo) return null;

  const metric = repo.metric;
  const platformLabel = lang === 'zh' ? repo.platformNameZh : repo.platformNameEn;
  const openPlatformLabel = `${t(lang, 'openOnPlatformPrefix')}${platformLabel}${t(lang, 'openOnPlatformSuffix')}`;

  const repoHref = safeHttpUrl(repo.url);
  const homepageHref = safeHttpUrl(repo.homepage);

  const commands: { kind: string; cmd: string }[] = [];
  const cleanInstallCmd = safeInstallCmd(repo.installCmd);
  if (!repo.isNonGithub && /^[A-Za-z0-9][A-Za-z0-9_.-]*\/[A-Za-z0-9_.-]+$/.test(repo.fullName)) {
    const ghClone = safeInstallCmd(`git clone https://github.com/${repo.fullName}.git`);
    if (ghClone) commands.push({ kind: 'git', cmd: ghClone });
    commands.push({ kind: 'gh', cmd: `gh repo clone ${repo.fullName}` });
  }
  if (cleanInstallCmd) {
    commands.push({ kind: 'install', cmd: cleanInstallCmd });
  } else if (repo.platformId === 'gitlab' && repoHref) {
    // Require both a displayable link and the stricter, unmodified HTTPS clone URL.
    const cloneUrl = safeGitCloneUrl(repo.url);
    const cloneCmd = cloneUrl ? safeInstallCmd(`git clone ${cloneUrl}`) : '';
    if (cloneCmd) commands.push({ kind: 'git', cmd: cloneCmd });
  }

  const matchedDomains = catalog.meta.domains.filter((_, i) => ((repo.domMask || 1 << repo.primaryDomIdx) & (1 << i)) !== 0);
  const matchedSources = catalog.meta.sources.filter((_, i) => (repo.srcMask & (1 << i)) !== 0);
  const showHomepage = Boolean(homepageHref) && homepageHref.replace(/\/$/, '') !== repoHref.replace(/\/$/, '');

  return modalPortal(
    <dialog
      {...dialog}
      aria-label={repo.fullName}
      className="fixed inset-0 m-0 h-full max-h-none w-full max-w-none overflow-hidden border-0 bg-transparent p-0 text-inherit open:flex justify-end backdrop:bg-transparent"
    >
      <div className="fixed inset-0 bg-black/40 backdrop-blur-[2px]" onClick={onClose} aria-hidden="true" />
      <div
        ref={panelRef}
        className="relative z-10 w-full max-w-xl h-full overflow-y-auto overscroll-contain scroll-py-3 border-l p-5 sm:p-7 space-y-6 sm:rounded-l-3xl"
        style={{
          backgroundColor: 'var(--bg-surface)',
          borderColor: 'var(--border-default)',
          boxShadow: 'var(--shadow-pop)',
        }}
      >
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="font-display text-2xl break-all">
                <RepoName fullName={repo.fullName} query="" />
              </h2>
              {repo.isNonGithub && (
                <PlatformBadge
                  platformId={repo.platformId}
                  nameZh={repo.platformNameZh}
                  nameEn={repo.platformNameEn}
                  lang={lang}
                  onClick={
                    onSelectPlatform
                      ? () => {
                          onSelectPlatform(repo.platformId);
                          onClose();
                        }
                      : undefined
                  }
                />
              )}
            </div>
            <BilingualDescription
              repo={repo}
              catalog={catalog}
              lang={lang}
              bilingualDesc
              emptyFallback={t(lang, 'noDescription')}
              className="mt-2 space-y-1.5"
              primaryClassName="text-sm leading-relaxed break-words [overflow-wrap:anywhere]"
              secondaryClassName="text-xs leading-relaxed break-words [overflow-wrap:anywhere] flex items-baseline gap-1.5"
              badgeStyle={{ borderColor: 'var(--border-default)' }}
            />
          </div>
          <button
            data-dialog-close
            ref={closeBtnRef}
            type="button"
            onClick={onClose}
            aria-label={t(lang, 'close')}
            className="press p-3 rounded-full border shrink-0 cursor-pointer hover:bg-[var(--accent-primary-soft)]"
            style={{ borderColor: 'var(--border-control)', color: 'var(--text-secondary)' }}
          >
            <X className="w-4 h-4" aria-hidden="true" />
          </button>
        </div>

        {/* Actions */}
        <div className="flex flex-wrap items-center gap-2">
          {repoHref && (
            <GlassButton
              asChild
              size="md"
              material="tinted"
              icon={<ArrowUpRight aria-hidden="true" />}
              className="bg-neutral-900 text-white dark:bg-white dark:text-neutral-900"
            >
              <a href={repoHref} target="_blank" rel="noopener noreferrer">
                {openPlatformLabel}
              </a>
            </GlassButton>
          )}

          {showHomepage && (
            <a
              href={homepageHref}
              target="_blank"
              rel="noopener noreferrer"
              className="press inline-flex items-center gap-1.5 h-10 px-4 rounded-full text-[13px] font-semibold border hover:bg-[var(--accent-primary-soft)]"
              style={{ borderColor: 'var(--border-control)', color: 'var(--text-primary)' }}
            >
              <ExternalLink className="w-3.5 h-3.5" aria-hidden="true" />
              <span>{t(lang, 'openHomepage')}</span>
            </a>
          )}
        </div>

        <div className="flex flex-wrap gap-2">
          <ToolActions repo={repo} />
          <Share key={repo.fullName} params={new URLSearchParams({ tool: repo.fullName })} />
        </div>

        {/* Metrics */}
        <div
          className="grid grid-cols-2 sm:grid-cols-4 gap-3 p-4 rounded-2xl border text-xs font-mono-num"
          style={{ backgroundColor: 'var(--bg-canvas)', borderColor: 'var(--border-default)' }}
        >
          {!repo.isNonGithub ? (
            <>
              <div className="min-w-0">
                <div style={{ color: 'var(--text-muted)' }}>{t(lang, 'starsLabel')}</div>
                <MetricCounter metric="stars" value={repo.stars} lang={lang} className="mt-0.5 font-semibold" iconClassName="w-3.5 h-3.5 shrink-0" />
              </div>
              <div className="min-w-0">
                <div style={{ color: 'var(--text-muted)' }}>{t(lang, 'forksLabel')}</div>
                <MetricCounter metric="forks" value={repo.forks} lang={lang} className="mt-0.5 font-semibold" iconClassName="w-3.5 h-3.5 shrink-0" />
              </div>
            </>
          ) : (
            <>
              <div className="min-w-0">
                <div style={{ color: 'var(--text-muted)' }}>{t(lang, 'platformLabel')}</div>
                <div className="mt-0.5 font-semibold truncate">{platformLabel}</div>
              </div>
              <div className="min-w-0">
                {repo.stars > 0 ? (
                  <>
                    <div style={{ color: 'var(--text-muted)' }}>{metricLabel(metric, lang)}</div>
                    <MetricCounter metric={metric} value={repo.stars} lang={lang} className="mt-0.5 font-semibold" iconClassName="w-3.5 h-3.5 shrink-0" />
                  </>
                ) : repo.releaseTag ? (
                  <>
                    <div style={{ color: 'var(--text-muted)' }}>{t(lang, 'releaseLabel')}</div>
                    <div className="mt-0.5 font-semibold truncate">{repo.releaseTag}</div>
                  </>
                ) : (
                  <>
                    <div style={{ color: 'var(--text-muted)' }}>{t(lang, 'createdLabel')}</div>
                    <div className="mt-0.5 font-semibold truncate">{repo.createdDate || '—'}</div>
                  </>
                )}
              </div>
            </>
          )}
          <div className="min-w-0">
            <div style={{ color: 'var(--text-muted)' }}>{t(lang, 'languageLabel')}</div>
            <div className="mt-0.5 font-semibold truncate">{repo.language}</div>
          </div>
          <div className="min-w-0">
            <div style={{ color: 'var(--text-muted)' }}>{t(lang, 'licenseLabel')}</div>
            <div className="mt-0.5 font-semibold truncate">{repo.license || '—'}</div>
          </div>
        </div>

        {/* Clone / Install Commands */}
        {commands.length > 0 && (
          <LiveAnnouncerProvider key={repo.fullName}>
            <CommandList commands={commands} lang={lang} isNonGithub={repo.isNonGithub} />
          </LiveAnnouncerProvider>
        )}

        {/* Domains & Subcategories */}
        <div>
          <h3 className="eyebrow mb-2.5">
            {t(lang, 'allDomainsLabel')}
          </h3>
          <div className="flex flex-wrap gap-1.5">
            {matchedDomains.map((d) => (
              <button
                key={d.id}
                type="button"
                onClick={() => {
                  onSelectDomain(d.id);
                  onClose();
                }}
                className="press px-3 py-1 rounded-full text-xs font-medium cursor-pointer"
                style={{ backgroundColor: 'var(--accent-primary)', color: 'var(--accent-primary-fg)' }}
              >
                {lang === 'zh' ? d.name_zh : d.name_en}
              </button>
            ))}
            {repo.subIdxs.map((si) => {
              const s = catalog.subcategories[si];
              if (!s) return null;
              return (
                <span
                  key={s.id}
                  className="px-3 py-1 rounded-full text-xs border"
                  style={{ borderColor: 'var(--border-default)', color: 'var(--text-secondary)' }}
                >
                  {lang === 'zh' ? s.name_zh : s.name_en}
                </span>
              );
            })}
          </div>
        </div>

        {/* Discovery Provenance */}
        <div>
          <h3 className="eyebrow mb-2.5">
            {t(lang, 'discoveryChannels')}
          </h3>
          <div className="flex flex-wrap gap-1.5">
            {matchedSources.map((src) => (
              <span
                key={src}
                className="px-2.5 py-0.5 rounded-full text-xs font-medium"
                style={{ backgroundColor: 'var(--accent-teal-soft)', color: 'var(--accent-teal)' }}
              >
                {SOURCE_LABELS[src]?.[lang] || src}
              </span>
            ))}
          </div>
        </div>

        {/* Topics */}
        {repo.topics.length > 0 && (
          <div>
            <h3 className="eyebrow mb-2.5">
              {t(lang, 'allTopics')}
            </h3>
            <div className="flex flex-wrap gap-1.5">
              {repo.topics.map((tp) => (
                <span
                  key={tp}
                  className="px-2 py-0.5 rounded-full text-xs font-mono-num border"
                  style={{ borderColor: 'var(--border-default)', color: 'var(--text-secondary)' }}
                >
                  #{tp}
                </span>
              ))}
            </div>
          </div>
        )}

        {/* Similar Repos */}
        {(isHydratingFull || similar.length > 0) && (
          <div>
            <h3 className="eyebrow mb-2.5">
              {t(lang, 'similarRepos')}
            </h3>
            {isHydratingFull ? (
              <p className="text-xs" style={{ color: 'var(--text-muted)' }}>
                {t(lang, 'hydratingSimilar')}
              </p>
            ) : (
              <div className="space-y-2">
                {similar.map((sim) => (
                  <button
                    key={sim.fullName}
                    type="button"
                    onClick={() => onInspect(sim)}
                    className="press w-full text-left p-3 rounded-xl border hover:border-[var(--border-strong)] cursor-pointer"
                    style={{ backgroundColor: 'var(--bg-canvas)', borderColor: 'var(--border-default)' }}
                  >
                    <div className="flex items-center justify-between gap-2 min-w-0">
                      <span className="text-[13px] font-semibold truncate">
                        <RepoName fullName={sim.fullName} query="" />
                      </span>
                      <span className="font-mono-num text-[11px] shrink-0" style={{ color: 'var(--text-muted)' }}>
                        {!sim.isNonGithub || sim.stars > 0 ? (
                          <>
                            <MetricCounter metric={sim.metric} value={sim.stars} lang={lang} display="glyph" />
                            {` · ${sim.language}`}
                          </>
                        ) : (
                          `${lang === 'zh' ? sim.platformNameZh : sim.platformNameEn} · ${sim.language}`
                        )}
                      </span>
                    </div>
                    <p className="mt-1 text-xs line-clamp-1" style={{ color: 'var(--text-secondary)' }}>
                      {sim.desc}
                    </p>
                  </button>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </dialog>
  );
}

// The app's live regions are inert while a native dialog is open. Keep these
// announcements inside the drawer, and ignore delayed writes after it closes.
function CommandList({ commands, lang, isNonGithub }: {
  commands: { kind: string; cmd: string }[];
  lang: Lang;
  isNonGithub: boolean;
}) {
  const { announce } = useLiveAnnouncer();
  const [copiedCmd, setCopiedCmd] = useState<string | null>(null);
  const copyTimerRef = useRef<number | null>(null);
  const attemptRef = useRef(0);
  useLayoutEffect(() => () => {
    attemptRef.current++;
    if (copyTimerRef.current !== null) window.clearTimeout(copyTimerRef.current);
  }, []);

  const copy = async (text: string, kind: string) => {
    if (/[\x00-\x1f\x7f]/.test(text)) return;
    const attempt = ++attemptRef.current;
    try {
      await navigator.clipboard.writeText(text);
      if (attempt !== attemptRef.current) return;
      setCopiedCmd(kind);
      announce(t(lang, 'copySuccessAnnouncement', { cmd: text }), 'polite');
      if (copyTimerRef.current !== null) {
        window.clearTimeout(copyTimerRef.current);
      }
      copyTimerRef.current = window.setTimeout(() => {
        copyTimerRef.current = null;
        setCopiedCmd(null);
      }, 1500);
    } catch {
      if (attempt !== attemptRef.current) return;
      setCopiedCmd(null);
      announce(t(lang, 'copyErrorAnnouncement'), 'assertive');
    }
  };

  return (
    <div className="space-y-2">
      <h3 className="eyebrow">
        {isNonGithub ? t(lang, 'installCommand') : t(lang, 'cloneRepo')}
      </h3>
      {commands.map((item) => (
        <div
          key={item.kind}
          className="flex items-center justify-between gap-2 px-3.5 py-2.5 rounded-xl border text-xs font-mono-num"
          style={{ backgroundColor: 'var(--bg-canvas)', borderColor: 'var(--border-default)' }}
        >
          <div className="flex items-center gap-2 min-w-0">
            <Terminal className="w-3.5 h-3.5 shrink-0" style={{ color: 'var(--text-muted)' }} aria-hidden="true" />
            <code className="whitespace-pre-wrap break-all">{item.cmd}</code>
          </div>
          <button
            type="button"
            aria-label={
              copiedCmd === item.kind
                ? `${t(lang, 'copied')}: ${item.cmd}`
                : `${t(lang, 'copy')}: ${item.cmd}`
            }
            onClick={() => copy(item.cmd, item.kind)}
            className="press shrink-0 min-h-8 inline-flex items-center gap-1 px-2.5 py-1 rounded-full border text-[11px] cursor-pointer hover:bg-[var(--accent-primary-soft)]"
            style={{ borderColor: 'var(--border-control)', color: 'var(--text-secondary)' }}
          >
            {copiedCmd === item.kind ? (
              <Check className="w-3 h-3" aria-hidden="true" />
            ) : (
              <Copy className="w-3 h-3" aria-hidden="true" />
            )}
            <span>{copiedCmd === item.kind ? t(lang, 'copied') : t(lang, 'copy')}</span>
          </button>
        </div>
      ))}
    </div>
  );
}
