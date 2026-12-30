import { type ReactElement, cloneElement, useId } from 'react'
import { Icon } from './Icon'
import s from './Field.module.css'

type Control = ReactElement<{ id?: string; className?: string; 'aria-invalid'?: boolean; 'aria-describedby'?: string }>

/** 이름, 입력 칸, 오류를 하나로 묶는다. 칸은 input이나 select를 그대로 넣는다. */
export function Field({ label, error, children }: { label: string; error?: string | null; children: Control }) {
  const id = useId()
  return (
    <div className={s.field}>
      <label htmlFor={id}>{label}</label>
      {cloneElement(children, { id, className: s.input, 'aria-invalid': !!error, 'aria-describedby': error ? `${id}-e` : undefined })}
      {error && <span id={`${id}-e`} className={s.error}><Icon name="warn" size={15} />{error}</span>}
    </div>
  )
}
