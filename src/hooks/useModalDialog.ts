import { useLayoutEffect, useRef, type KeyboardEvent, type SyntheticEvent } from 'react';

// Native showModal() isolates the rest of the document, including newly rendered
// children. Keep scrolling locked until the last drawer has left the top layer.
let openCount = 0;
let bodyOverflow = '';
let rootOverflow = '';

function wrapTab(event: KeyboardEvent<HTMLDialogElement>) {
  if (event.key !== 'Tab' || event.defaultPrevented || event.altKey || event.ctrlKey || event.metaKey) return;
  const controls = event.currentTarget.querySelectorAll<HTMLElement>(
    'a[href], button, input, select, textarea, [tabindex]'
  );
  const visible = Array.from(controls).filter(el =>
    el.tabIndex >= 0 && !el.matches(':disabled') && !el.closest('[inert]') &&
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
      bodyOverflow = document.body.style.overflow;
      rootOverflow = document.documentElement.style.overflow;
      document.body.style.overflow = document.documentElement.style.overflow = 'hidden';
    }
    dialog.querySelector<HTMLElement>('[data-dialog-close]')?.focus({ preventScroll: true });
    return () => {
      dialog.close();
      if (--openCount === 0) {
        document.body.style.overflow = bodyOverflow;
        document.documentElement.style.overflow = rootOverflow;
      }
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
