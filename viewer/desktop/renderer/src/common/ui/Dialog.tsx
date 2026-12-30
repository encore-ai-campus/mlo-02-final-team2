import { type ReactNode, useEffect, useId, useRef } from 'react'
import s from './Dialog.module.css'

/** 브라우저의 dialog를 쓴다. 초점을 안에 가두고 Esc로 닫힌다. */
export function Dialog({ title, onClose, children }: { title: string; onClose(): void; children: ReactNode }) {
  const ref = useRef<HTMLDialogElement>(null)
  const id = useId()
  useEffect(() => {
    const d = ref.current!
    d.showModal()
    return () => d.close()
  }, [])
  return (
    <dialog
      ref={ref} className={s.dialog} aria-labelledby={id}
      onCancel={(e) => {
        e.preventDefault()
        onClose()
      }}
    >
      <h2 id={id}>{title}</h2>
      {children}
    </dialog>
  )
}
