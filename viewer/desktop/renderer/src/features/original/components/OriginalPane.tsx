import { useRef } from 'react'
import type { EventItem, OriginalClip } from '@shared/types'
import { MESSAGES } from '@common/bridge/messages'
import { Button, Icon, Skeleton, StatePanel } from '@common/ui'
import { replay } from '@features/replay'
import { useOriginal } from '../model/useOriginal'
import { useVideoClock } from '../model/useVideoClock'
import { ConfirmDialog } from './ConfirmDialog'
import s from './Original.module.css'

const to3d = () => replay.show('skeleton')
const Back = () => <Button kind="primary" icon="cube" onClick={to3d}>3D 모델링 뷰 보기</Button>

/** 아직 없거나 지워진 원본은 서버에 묻지 않고 바로 알린다. */
export function OriginalPane({ event }: { event: EventItem }) {
  const { state } = event.original
  if (state === 'ready') return <Opened eventId={event.id} />
  const m = state === 'waiting'
    ? { title: '원본이 아직 도착하지 않았어요', body: '집 엣지가 암호화해서 보내는 중이에요. 3D 모델링 뷰는 지금 볼 수 있어요.' }
    : state === 'expired' ? MESSAGES.expired : { title: '이 사건에는 원본 영상이 없어요', body: '위험이 감지된 구간만 원본을 보내요.' }
  return <div className={s.center}><StatePanel center icon="film" tone="warning" title={m.title} actions={<Back />}>{m.body}</StatePanel></div>
}

function Opened({ eventId }: { eventId: string }) {
  const { state, retry } = useOriginal(eventId)
  if (state.phase === 'open') return <Player clip={state.clip} />
  if (state.phase === 'loading') return <div className={s.center}><div className={s.wait}><Skeleton label="원본을 받아 푸는 중" count={1} height={8} /><p>원본을 받아 이 PC에서 푸는 중이에요.</p></div></div>
  if (state.code === 'cancelled') return null
  if (state.code === 'insufficient_user_authentication') return <ConfirmDialog onApproved={retry} onClose={to3d} />
  const m = MESSAGES[state.code]
  return (
    <div className={s.center}>
      <StatePanel center icon="film" tone="danger" title={m.title} actions={<><Button icon="refresh" onClick={retry}>다시 시도</Button><Back /></>}>
        {state.code === 'unavailable' ? '인터넷 연결을 확인해 주세요.' : m.body}
      </StatePanel>
    </div>
  )
}

function Player({ clip }: { clip: OriginalClip }) {
  const video = useRef<HTMLVideoElement>(null)
  useVideoClock(video)
  return (
    <>
      <video ref={video} className={s.video} src={clip.url} muted playsInline disablePictureInPicture aria-label={`카메라 ${clip.cameraNo}의 원본 영상`} />
      <div className={s.chip} data-at="top-left"><Icon name="lock" size={17} />실제 영상 · 카메라 {clip.cameraNo} · 이 PC 안에서만 풀어서 보여 줘요</div>
      <button type="button" className={s.chip} data-at="bottom-right" onClick={() => replay.toCamera(clip.cameraNo)}><Icon name="cube" size={18} />이 카메라 시점으로 3D 보기</button>
    </>
  )
}
