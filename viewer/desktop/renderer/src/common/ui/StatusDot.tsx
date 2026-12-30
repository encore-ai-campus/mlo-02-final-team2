import s from './StatusDot.module.css'

export function StatusDot({ tone, children }: { tone: 'ok' | 'warning' | 'danger'; children: string }) {
  return <span className={s.dot} style={{ color: `var(--${tone})` }}>{children}</span>
}
