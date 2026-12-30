import { useMemo, useState } from 'react'
import type { EventGrade, EventItem } from '@shared/types'
import { codeOf } from '@common/bridge'
import { MESSAGES } from '@common/bridge/messages'
import { Button, Skeleton, StatePanel } from '@common/ui'
import { dayKey, dayTitle } from '@common/utils/time'
import { useEvents } from '../api/useEvents'
import { dismiss, useArrivals } from '../model/arrivals'
import { GRADES } from '../model/labels'
import { EventCard } from './EventCard'
import s from './Events.module.css'

export function EventList({ homeId, eventId, onPick }: { homeId: string; eventId: string | undefined; onPick(id: string): void }) {
  const q = useEvents(homeId)
  const [grade, setGrade] = useState<EventGrade | 'all'>('all')
  const arrived = useArrivals((a) => a.id)
  const days = useMemo(() => {
    const m = new Map<string, EventItem[]>()
    for (const e of q.data ?? []) if (grade === 'all' || e.grade === grade) m.set(dayKey(e.at), [...(m.get(dayKey(e.at)) ?? []), e])
    return [...m.values()]
  }, [q.data, grade])
  const pick = (id: string) => {
    if (id === arrived) dismiss()
    onPick(id)
  }

  return (
    <aside aria-label="사건 목록" className={s.list}>
      <div className={s.head}>
        <h1>사건</h1>
        <select aria-label="등급 고르기" value={grade} onChange={(e) => setGrade(e.target.value as EventGrade | 'all')}>
          <option value="all">모든 등급</option>
          {Object.entries(GRADES).map(([k, g]) => <option key={k} value={k}>{g.label}</option>)}
        </select>
      </div>
      {arrived && arrived !== eventId && (
        <div role="alert" className={s.arrived}>
          <span>새 사건이 왔어요</span>
          <Button kind="primary" onClick={() => { setGrade('all'); pick(arrived) }}>보기</Button>
        </div>
      )}
      <div className={s.scroll}>
        {q.isPending && <Skeleton label="사건을 불러오는 중" />}
        {q.isError && !q.data && (
          <StatePanel icon="wifi" tone="danger" title={MESSAGES[codeOf(q.error)].title} actions={<Button kind="primary" icon="refresh" busy={q.isFetching && '불러오는 중'} onClick={() => void q.refetch()}>다시 시도</Button>}>
            인터넷 연결을 확인해 주세요.
          </StatePanel>
        )}
        {q.data && days.length === 0 && (
          <StatePanel icon="empty" tone="info" title={q.data.length ? '이 등급의 사건이 없어요' : '아직 사건이 없어요'}>
            {q.data.length ? '다른 등급을 골라 보세요.' : '위험이 감지되면 여기에 시간순으로 쌓여요.'}
          </StatePanel>
        )}
        {days.map((items) => (
          <section key={items[0].id}>
            <h2>{dayTitle(items[0].at)}</h2>
            <div className={s.day}>{items.map((e) => <EventCard key={e.id} event={e} on={e.id === eventId} onPick={() => pick(e.id)} />)}</div>
          </section>
        ))}
      </div>
    </aside>
  )
}
