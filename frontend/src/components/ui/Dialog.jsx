import { useEffect, useId, useRef } from 'react';

/** @param {{open: boolean, title: string, description?: string, closeDisabled?: boolean, onClose: () => void, children: import('react').ReactNode}} props */
export function Dialog({ open, title, description, closeDisabled = false, onClose, children }) {
  const dialogRef = useRef(/** @type {HTMLDialogElement | null} */ (null));
  const titleId = useId();
  const descriptionId = useId();

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return undefined;
    if (open && !dialog.open) dialog.showModal();
    if (!open && dialog.open) dialog.close();
    return () => { if (dialog.open) dialog.close(); };
  }, [open]);

  return <dialog ref={dialogRef} className="slice-dialog" aria-labelledby={titleId} aria-describedby={description ? descriptionId : undefined} onCancel={(event) => { event.preventDefault(); if (!closeDisabled) onClose(); }}>
    <header className="slice-dialog-heading"><div><h2 id={titleId}>{title}</h2>{description && <p id={descriptionId}>{description}</p>}</div><button type="button" className="slice-icon-button" aria-label="Close dialog" onClick={onClose} disabled={closeDisabled}>×</button></header>
    <div className="slice-dialog-body">{children}</div>
  </dialog>;
}

/** @param {{open: boolean, title: string, message: string, confirmLabel: string, busy?: boolean, onCancel: () => void, onConfirm: () => void}} props */
export function ConfirmDialog({ open, title, message, confirmLabel, busy = false, onCancel, onConfirm }) {
  return <Dialog open={open} title={title} closeDisabled={busy} onClose={onCancel}>
    <p className="slice-dialog-message">{message}</p>
    <div className="slice-dialog-actions"><button type="button" className="slice-button" onClick={onCancel} disabled={busy}>Cancel</button><button type="button" className="slice-primary danger-action" onClick={onConfirm} disabled={busy}>{busy ? 'Working…' : confirmLabel}</button></div>
  </Dialog>;
}
