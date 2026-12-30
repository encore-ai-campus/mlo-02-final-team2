import type { EventItem } from '@shared/types'
import { Badge, Card } from '@common/ui'
import { dayAndSeconds } from '@common/utils/time'
import { GRADES } from '../model/labels'
import s from './Events.module.css'

export function EventSummary({ event }: { event: EventItem }) {
  const g = GRADES[event.grade]
  return (
    <Card>
      <div className={s.when}><Badge tone={g.tone} icon={g.icon}>{g.label}</Badge>{dayAndSeconds(event.at)}</div>
      <h2 className={s.name}>{event.title}</h2>
      <p>{event.description ?? '설명을 만들고 있어요.'}</p>
      {event.description && event.kind !== 'edge' && <p className={s.small}>AI가 쓴 설명이에요. 화면으로 직접 확인해 주세요.</p>}
    </Card>
  )
}
