import type { ReactNode } from 'react'
import { cx } from '../utils/cx'
import type { Tone } from './Badge'
import { Icon, type IconName } from './Icon'
import s from './StatePanel.module.css'

type Props = { icon: IconName; tone: Tone; title: string; children?: ReactNode; actions?: ReactNode; center?: boolean }

export function StatePanel({ icon, tone, title, children, actions, center }: Props) {
  return (
    <div className={cx(s.panel, center && s.center)} role={tone === 'danger' ? 'alert' : 'status'}>
      <span className={s.icon} style={{ background: `var(--${tone === 'info' ? 'primary' : tone}-soft)`, color: `var(--${tone === 'info' ? 'primary' : tone})` }}><Icon name={icon} size={25} /></span>
      <h2>{title}</h2>
      {children && <p>{children}</p>}
      {actions && <div className={s.actions}>{actions}</div>}
    </div>
  )
}
