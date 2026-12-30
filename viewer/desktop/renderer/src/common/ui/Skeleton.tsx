import s from './Skeleton.module.css'

export function Skeleton({ label, count = 3, height = 96 }: { label: string; count?: number; height?: number }) {
  return (
    <div role="status" aria-label={label} className={s.list}>
      {Array.from({ length: count }, (_, i) => <span key={i} className={s.bar} style={{ height }} />)}
    </div>
  )
}
