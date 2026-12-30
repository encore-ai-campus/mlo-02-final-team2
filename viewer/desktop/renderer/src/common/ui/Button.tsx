import type { ButtonHTMLAttributes } from 'react'
import { cx } from '../utils/cx'
import s from './Button.module.css'
import { Icon, type IconName } from './Icon'

type Props = Omit<ButtonHTMLAttributes<HTMLButtonElement>, 'type'> & {
  kind?: 'primary' | 'secondary' | 'danger' | 'ghost'
  icon?: IconName
  /** 응답을 기다리는 동안 보일 글자. 있으면 스스로 잠긴다. */
  busy?: string | false
  submit?: boolean
}

export function Button({ kind = 'secondary', icon, busy, submit, disabled, className, children, ...rest }: Props) {
  return (
    <button type={submit ? 'submit' : 'button'} className={cx(s.button, s[kind], !children && s.square, className)} disabled={disabled || !!busy} aria-busy={!!busy || undefined} {...rest}>
      {busy ? <span className={s.spin}><Icon name="refresh" size={17} /></span> : icon && <Icon name={icon} size={18} />}
      {busy || children}
    </button>
  )
}
