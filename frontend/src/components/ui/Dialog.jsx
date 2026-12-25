import { useEffect, useId, useRef } from 'react';

/** @param {{open: boolean, title: string, description?: string, closeDisabled?: boolean, returnFocusTarget?: HTMLElement | null, onClose: () => void, children: import('react').ReactNode}} props */
export function Dialog({ open, title, description, closeDisabled = false, returnFocusTarget = null, onClose, children }) {
  const dialogRef = useRef(/** @type {HTMLDialogElement | null} */ (null));
  const previouslyFocusedRef = useRef(/** @type {HTMLElement | null} */ (null));
  const titleId = useId();
  const descriptionId = useId();

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return undefined;

    const closeAndRestoreFocus = () => {
      if (dialog.open) dialog.close();
      const previouslyFocused = previouslyFocusedRef.current;
      previouslyFocusedRef.current = null;
      if (previouslyFocused?.isConnected && !previouslyFocused.hasAttribute('disabled')) {
        previouslyFocused.focus();
      }
    };

    if (open && !dialog.open) {
      const activeElement = returnFocusTarget || document.activeElement;
      previouslyFocusedRef.current = activeElement instanceof globalThis.HTMLElement ? activeElement : null;
      dialog.showModal();
    }
    if (!open) closeAndRestoreFocus();
    return closeAndRestoreFocus;
  }, [open, returnFocusTarget]);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!open || !dialog) return undefined;

    /** @param {Element} element @returns {element is HTMLElement} */
    const isVisibleFocusable = (element) => element instanceof globalThis.HTMLElement
      && !element.hasAttribute('hidden')
      && element.getAttribute('aria-hidden') !== 'true'
      && element.getClientRects().length > 0;

    /** @param {KeyboardEvent} event */
    const handleTabKey = (event) => {
      if (event.key !== 'Tab' || !dialog.open || event.defaultPrevented) return;
      const focusable = Array.from(dialog.querySelectorAll(
        'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])',
      )).filter(isVisibleFocusable);
      const first = focusable[0];
      const last = focusable[focusable.length - 1];
      const active = document.activeElement;

      if (!first || !last) {
        event.preventDefault();
        dialog.focus();
      } else if (!dialog.contains(active)) {
        event.preventDefault();
        (event.shiftKey ? last : first).focus();
      } else if (event.shiftKey && (active === first || active === dialog)) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && active === last) {
        event.preventDefault();
        first.focus();
      }
    };

    document.addEventListener('keydown', handleTabKey, true);
    return () => document.removeEventListener('keydown', handleTabKey, true);
  }, [open]);

  return <dialog ref={dialogRef} className="slice-dialog" tabIndex={-1} aria-labelledby={titleId} aria-describedby={description ? descriptionId : undefined} onCancel={(event) => { event.preventDefault(); if (!closeDisabled) onClose(); }}>
    <header className="slice-dialog-heading"><div><h2 id={titleId}>{title}</h2>{description && <p id={descriptionId}>{description}</p>}</div><button type="button" className="slice-icon-button" aria-label="Close dialog" onClick={onClose} disabled={closeDisabled}>×</button></header>
    <div className="slice-dialog-body">{children}</div>
  </dialog>;
}

/** @param {{open: boolean, title: string, message: string, confirmLabel: string, busy?: boolean, returnFocusTarget?: HTMLElement | null, onCancel: () => void, onConfirm: () => void}} props */
export function ConfirmDialog({ open, title, message, confirmLabel, busy = false, returnFocusTarget = null, onCancel, onConfirm }) {
  return <Dialog open={open} title={title} description={message} closeDisabled={busy} returnFocusTarget={returnFocusTarget} onClose={onCancel}>
    <div className="slice-dialog-actions"><button type="button" className="slice-button" onClick={onCancel} disabled={busy}>Cancel</button><button type="button" className="slice-primary danger-action" onClick={onConfirm} disabled={busy}>{busy ? 'Working…' : confirmLabel}</button></div>
  </Dialog>;
}
