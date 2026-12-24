import { useLayoutEffect, useRef, type ReactElement, type KeyboardEvent, type SyntheticEvent } from 'react';
import { createPortal } from 'react-dom';

// Keep the app root isolated from the dialog. A server-side render has no DOM target.
export function modalPortal(dialog: ReactElement) {
  return typeof document === 'undefined' ? dialog : createPortal(dialog, document.body);
}

// Native showModal() isolates the rest of the document, including newly rendered
// children. Keep scrolling locked until the last drawer has left the top layer.
let openCount = 0;
let bodyOverflow = '';
let rootOverflow = '';
let background: { root: HTMLElement; inert: boolean; hidden: string | null } | undefined;

function wrapTab(event: KeyboardEvent<HTMLDialogElement>) {
  if (event.key !== 'Tab' || event.defaultPrevented || event.altKey || event.ctrlKey || event.metaKey) return;
  const controls = event.currentTarget.querySelectorAll<HTMLElement>(
    'a[href], area[href], button, input, select, textarea, summary, iframe, [contenteditable], [tabindex]'
  );
  const visible = Array.from(controls).filter(el =>
    el.tabIndex >= 0 && !el.matches(':disabled') && !el.closest('[hidden], [inert]') &&
    el.getClientRects().length && getComputedStyle(el).visibility === 'visible'
  );
  const index = visible.findIndex(el => el === document.activeElement);
  if (index < 0 || (event.shiftKey ? index === 0 : index === visible.length - 1)) {
    event.preventDefault();
    visible[event.shiftKey ? visible.length - 1 : 0]?.focus();
  }
}

export function useModalDialog(open: boolean, onDismiss: () => void) {
  const ref = useRef<HTMLDialogElement>(null);
  useLayoutEffect(() => {
    const dialog = ref.current;
    if (!open || !dialog) return;
    const previous = document.activeElement;
    dialog.showModal();
    if (openCount++ === 0) {
      const root = document.getElementById('root');
      if (root && !root.contains(dialog)) {
        background = { root, inert: root.inert, hidden: root.getAttribute('aria-hidden') };
        root.inert = true;
        root.setAttribute('aria-hidden', 'true');
      }
      bodyOverflow = document.body.style.overflow;
      rootOverflow = document.documentElement.style.overflow;
      document.body.style.overflow = document.documentElement.style.overflow = 'hidden';
    }
    dialog.querySelector<HTMLElement>('[data-dialog-close]')?.focus({ preventScroll: true });
    return () => {
      if (--openCount === 0) {
        if (background) {
          const { root, inert, hidden } = background;
          root.inert = inert;
          if (hidden === null) root.removeAttribute('aria-hidden');
          else root.setAttribute('aria-hidden', hidden);
          background = undefined;
        }
        document.body.style.overflow = bodyOverflow;
        document.documentElement.style.overflow = rootOverflow;
      }
      dialog.close();
      // Conditional rendering can remove the dialog before native focus restoration.
      if (previous instanceof HTMLElement && previous.isConnected) previous.focus({ preventScroll: true });
    };
  }, [open]);

  return {
    ref,
    'aria-modal': true,
    onKeyDown: wrapTab,
    onCancel(event: SyntheticEvent<HTMLDialogElement>) {
      event.preventDefault();
      onDismiss();
    },
  };
}
