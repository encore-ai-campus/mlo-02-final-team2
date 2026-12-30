import { NavLink } from 'react-router'
import { cx } from '../utils/cx'
import s from './Tabs.module.css'

export function Tabs({ label, items }: { label: string; items: { to: string; label: string }[] }) {
  return (
    <nav aria-label={label} className={s.tabs}>
      {items.map((i) => <NavLink key={i.to} to={i.to} draggable={false} className={({ isActive }) => cx(s.tab, isActive && s.on)}>{i.label}</NavLink>)}
    </nav>
  )
}
