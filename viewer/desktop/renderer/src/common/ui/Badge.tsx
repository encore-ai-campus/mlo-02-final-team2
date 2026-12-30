import s from './Badge.module.css'
import { Icon, type IconName } from './Icon'

export type Tone = 'danger' | 'warning' | 'ok' | 'info'

export function Badge({ tone, icon, children }: { tone: Tone; icon?: IconName; children: string }) {
  return (
    <span className={`${s.badge} ${s[tone]}`}>
      {icon && <Icon name={icon} size={14} />}
      {children}
    </span>
  )
}
