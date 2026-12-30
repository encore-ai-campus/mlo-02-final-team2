import type { EventItem } from '@shared/types'
import { Badge } from '@common/ui'
import { cx } from '@common/utils/cx'
import { clockText } from '@common/utils/time'
import { answerText, GRADES } from '../model/labels'
import s from './Events.module.css'

export function EventCard({ event, on, onPick }: { event: EventItem; on: boolean; onPick(): void }) {
  const g = GRADES[event.grade]
  return (
    <button type="button" className={cx(s.card, on && s.on)} aria-pressed={on} onClick={onPick}>
      <span className={s.top}><Badge tone={g.tone} icon={g.icon}>{g.label}</Badge><span>{clockText(event.at)}</span></span>
      <strong>{event.title}</strong>
      <span className={cx(s.answer, event.grade === 'urgent' && !event.feedback && s.open)}>{answerText(event)}</span>
    </button>
  )
}
