import { useEffect, useEffectEvent, useRef, useState } from 'react'
import { type Floor, type Label, ZoneView } from '@viewer/skeleton/ZoneView'
import { type DraftZone, TYPES } from '../model/draft'
import s from './Zones.module.css'

type Props = { zones: DraftZone[]; selected: string | null; hint: string; onPoint(p: Floor): void; onClose(): void }

export function ZoneCanvas({ zones, selected, hint, onPoint, onClose }: Props) {
  const box = useRef<HTMLDivElement>(null)
  const view = useRef<ZoneView | null>(null)
  const [labels, setLabels] = useState<Label[]>([])
  const floor = useEffectEvent(onPoint)
  const first = useEffectEvent(onClose)

  useEffect(() => {
    const v = new ZoneView(box.current!, {
      onFloor: (p) => floor(p),
      onFirstPoint: () => first(),
      // 자리가 그대로면 다시 그리지 않는다.
      onLabels: (next) => setLabels((old) => (JSON.stringify(old) === JSON.stringify(next) ? old : next)),
    })
    view.current = v
    return () => {
      v.close()
      view.current = null
    }
  }, [])
  useEffect(() => {
    view.current?.set(zones.map((z) => ({ id: z.id, color: TYPES[z.type].color, points: z.points, closed: z.closed, active: z.id === selected, label: z.name || '이름 없음' })))
  }, [zones, selected])

  return (
    <section aria-label="위에서 본 방" className={s.stage}>
      <div ref={box} className={s.canvas} data-testid="zone-canvas" />
      {labels.map((l) => <span key={l.id} className={s.label} style={{ left: l.x, top: l.y, background: l.color }}>{l.text}</span>)}
      <p className={s.hint}>{hint}</p>
    </section>
  )
}
