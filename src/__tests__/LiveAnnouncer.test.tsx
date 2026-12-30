// @vitest-environment jsdom
import { act } from 'react';
import { createRoot, type Root } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { LiveAnnouncerProvider, useLiveAnnouncer } from '../components/LiveAnnouncer';

describe('LiveAnnouncerProvider (open-bio-index)', () => {
  let rootContainer: HTMLDivElement;
  let root: Root | null = null;
  let rafQueue: Array<FrameRequestCallback> = [];
  let originalRaf: typeof window.requestAnimationFrame;
  let originalCancelRaf: typeof window.cancelAnimationFrame;

  const flushRaf = () => {
    const callbacks = rafQueue.splice(0, rafQueue.length);
    for (const cb of callbacks) cb(16);
  };

  beforeEach(() => {
    (globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;
    rafQueue = [];
    originalRaf = window.requestAnimationFrame;
    originalCancelRaf = window.cancelAnimationFrame;
    window.requestAnimationFrame = (cb: FrameRequestCallback) => {
      rafQueue.push(cb);
      return rafQueue.length;
    };
    window.cancelAnimationFrame = () => {};

    rootContainer = document.createElement('div');
    rootContainer.id = 'root';
    document.body.appendChild(rootContainer);
  });

  afterEach(() => {
    if (root) {
      act(() => {
        root!.unmount();
      });
      root = null;
    }
    rootContainer.remove();
    window.requestAnimationFrame = originalRaf;
    window.cancelAnimationFrame = originalCancelRaf;
  });

  it('portals role="status" and role="alert" directly to document.body outside #root', () => {
    let triggerAnnounce: ReturnType<typeof useLiveAnnouncer>['announce'] = () => {};
    function Harness() {
      const { announce } = useLiveAnnouncer();
      triggerAnnounce = announce;
      return <div>app</div>;
    }

    root = createRoot(rootContainer);
    act(() => {
      root!.render(
        <LiveAnnouncerProvider>
          <Harness />
        </LiveAnnouncerProvider>
      );
    });

    const status = document.body.querySelector(':scope > [role="status"]');
    const alert = document.body.querySelector(':scope > [role="alert"]');

    expect(status).not.toBeNull();
    expect(alert).not.toBeNull();
    expect(rootContainer.contains(status)).toBe(false);
    expect(rootContainer.contains(alert)).toBe(false);
    expect(status?.getAttribute('aria-live')).toBe('polite');
    expect(status?.getAttribute('aria-atomic')).toBe('true');
    expect(alert?.getAttribute('aria-live')).toBe('assertive');
    expect(alert?.getAttribute('aria-atomic')).toBe('true');

    // Simulate modal hiding #root
    rootContainer.setAttribute('aria-hidden', 'true');
    (rootContainer as HTMLElement & { inert?: boolean }).inert = true;

    act(() => {
      triggerAnnounce('Exported 10 tools', 'polite');
    });
    expect(status?.textContent).toBe('');
    act(() => {
      flushRaf();
    });
    expect(status?.textContent).toBe('Exported 10 tools');

    act(() => {
      triggerAnnounce('Copy failed', 'assertive');
    });
    act(() => {
      flushRaf();
    });
    expect(alert?.textContent).toBe('Copy failed');

    // Consecutive identical announcement clears first, then re-applies
    act(() => {
      triggerAnnounce('Copy failed', 'assertive');
    });
    expect(alert?.textContent).toBe('');
    act(() => {
      flushRaf();
    });
    expect(alert?.textContent).toBe('Copy failed');
  });
});
