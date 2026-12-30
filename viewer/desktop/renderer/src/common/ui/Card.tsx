import type { ReactNode } from 'react'
import s from './Card.module.css'

export function Card({ title, children }: { title?: string; children: ReactNode }) {
  return (
    <section className={s.card}>
      {title && <h2>{title}</h2>}
      {children}
    </section>
  )
}
