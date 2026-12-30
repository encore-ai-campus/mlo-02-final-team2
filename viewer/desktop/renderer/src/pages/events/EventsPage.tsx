import { useQueryClient } from '@tanstack/react-query'
import { useEffect, useEffectEvent } from 'react'
import { Navigate, useNavigate, useParams } from 'react-router'
import type { EventItem } from '@shared/types'
import { eventsKey, EventList, EventSummary, useEvents } from '@features/events'
import { FeedbackCard } from '@features/feedback'
import { OriginalPane } from '@features/original'
import { FloorPlan, replay, SceneStage, Timeline, useReplayData, ViewSwitch } from '@features/replay'
import { codeOf } from '@common/bridge'
import { MESSAGES } from '@common/bridge/messages'
import { Button, Card, Skeleton, StatePanel } from '@common/ui'
import { dateText } from '@common/utils/time'
import s from './EventsPage.module.css'

export function EventsPage() {
  const { homeId = '', eventId } = useParams()
  const go = useNavigate()
  const cache = useQueryClient()
  const events = useEvents(homeId).data
  const event = events?.find((e) => e.id === eventId)
  const pick = (id: string) => void go(`/homes/${homeId}/events/${id}`)
  // 주소로 못 박아 둔다. 그래야 새 사건이 와도 보던 화면이 바뀌지 않는다.
  if (!eventId && events?.[0]) return <Navigate to={`/homes/${homeId}/events/${events[0].id}`} replace />
  return (
    <main className={s.page}>
      <EventList homeId={homeId} eventId={event?.id} onPick={pick} />
      <div className={s.center}>{event ? <Watch key={event.id} event={event} /> : events && events.length > 0 && <div className={s.fill}><StatePanel center icon="empty" tone="info" title="이 사건을 찾을 수 없어요">왼쪽 목록에서 다른 사건을 골라 주세요.</StatePanel></div>}</div>
      <aside aria-label="사건 정보" className={s.side}>
        {event && (
          <>
            <EventSummary event={event} />
            {event.replay !== 'none' && <Card title="방 평면도"><FloorPlan covered={event.kind === 'unseen' ? event.cameraNo : null} /></Card>}
            {event.grade === 'urgent' && <FeedbackCard key={event.id} eventId={event.id} answer={event.feedback} onSaved={() => {
              void cache.invalidateQueries({ queryKey: eventsKey(homeId) })
              void cache.invalidateQueries({ queryKey: ['homes'] })
            }} />}
            {event.original.state === 'ready' && event.original.until && <p className={s.until}>원본 영상은 {dateText(event.original.until)}까지 볼 수 있어요.</p>}
          </>
        )}
      </aside>
    </main>
  )
}

/** 사건 하나를 보는 가운데 자리. 사건이 바뀌면 처음부터 다시 만든다. */
function Watch({ event }: { event: EventItem }) {
  const q = useReplayData(event.id, event.replay === 'ready')
  const data = q.data
  useEffect(() => {
    if (data) replay.open(data)
    return replay.leave
  }, [data])
  useKeys(!!data)

  if (!data) {
    const m = event.replay === 'none' ? { title: '재생할 장면이 없는 사건이에요', body: '사람의 움직임이 아니라 기기 상태를 알리는 기록이에요.' } : event.replay === 'waiting' ? MESSAGES.not_ready : q.isError ? MESSAGES[codeOf(q.error)] : null
    return (
      <div className={s.fill}>
        {m ? <StatePanel center icon={q.isError ? 'warn' : 'clock'} tone={q.isError ? 'danger' : 'info'} title={m.title} actions={q.isError && <Button kind="primary" icon="refresh" busy={q.isFetching && '불러오는 중'} onClick={() => void q.refetch()}>다시 시도</Button>}>{m.body}</StatePanel>
          : <div className={s.loading}><Skeleton label="사건 자료를 불러오는 중" count={1} height={320} /></div>}
      </div>
    )
  }
  return (
    <>
      <ViewSwitch />
      <SceneStage original={<OriginalPane event={event} />} />
      <Timeline />
    </>
  )
}

/** 스페이스는 재생과 멈춤, 화살표는 0.1초 이동. 단추나 입력 칸에 있을 때는 그쪽에 맡긴다. */
function useKeys(on: boolean): void {
  const press = useEffectEvent((e: KeyboardEvent) => {
    const at = e.target as HTMLElement
    if (e.ctrlKey || e.altKey || e.metaKey || at.closest('input, select, textarea, dialog')) return
    if (e.key === ' ' && !at.closest('button, a')) replay.toggle()
    else if (e.key === 'ArrowLeft') replay.step(-1)
    else if (e.key === 'ArrowRight') replay.step(1)
    else return
    e.preventDefault()
  })
  useEffect(() => {
    if (!on) return
    const f = (e: KeyboardEvent) => press(e)
    window.addEventListener('keydown', f)
    return () => window.removeEventListener('keydown', f)
  }, [on])
}
