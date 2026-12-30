import { useState } from 'react'
import type { TrialAction } from '@shared/types'
import { bridge } from '@common/bridge'
import s from './TrialMenu.module.css'

/** 서버 없이 여러 상황을 만들어 보는 메뉴. 시험판에만 있다. */
export default function TrialMenu() {
  const [items, setItems] = useState<TrialAction[] | null>(null)
  const show = (r: Awaited<ReturnType<typeof bridge.trial.list>>) => r.ok && setItems(r.data)
  return (
    <div className={s.menu} onKeyDown={(e) => e.key === 'Escape' && setItems(null)}>
      <button type="button" className={s.open} aria-expanded={!!items} onClick={() => (items ? setItems(null) : void bridge.trial.list().then(show))}>시험판</button>
      {items && (
        <>
          <div className={s.back} onClick={() => setItems(null)} />
          <div className={s.list} role="group" aria-label="상황 만들기">
            {items.map((i) => <button key={i.id} type="button" aria-pressed={i.on ?? undefined} onClick={() => void bridge.trial.run(i.id).then(show)}><span>{i.label}</span>{i.on !== null && <strong>{i.on ? '켜짐' : '꺼짐'}</strong>}</button>)}
          </div>
        </>
      )}
    </div>
  )
}
