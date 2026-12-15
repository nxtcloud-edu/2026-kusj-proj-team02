import { useEffect, useRef, type ReactNode } from 'react';

export function Panel({ title, onClose, children, filter = false, full = false, sheet = false }: { title: string; onClose: () => void; children: ReactNode; filter?: boolean; full?: boolean; sheet?: boolean }) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const opener = document.activeElement as HTMLElement | null;
    const dialog = ref.current;
    dialog?.showModal();
    dialog?.querySelector<HTMLElement>('[data-autofocus]')?.focus();
    return () => { dialog?.close(); opener?.focus({ preventScroll: true }); };
  }, []);
  return <dialog ref={ref} className={`conversation-panel ${filter ? 'filter-panel' : ''} ${full ? 'full-panel' : ''} ${sheet ? 'bottom-sheet' : ''}`} aria-label={title} onCancel={event => { event.preventDefault(); onClose(); }}>
    <header hidden={full}><h2>{title}</h2><button className="chat-text-button" onClick={onClose}>{filter ? '닫기' : '대화로 돌아가기'}</button></header>
    {children}
  </dialog>;
}
