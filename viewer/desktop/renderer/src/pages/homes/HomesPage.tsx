import { Navigate, useLocation, useNavigate } from 'react-router'
import { AuthLayout } from '@features/auth'
import { HomeCard, useHomes } from '@features/homes'
import { codeOf } from '@common/bridge'
import { MESSAGES } from '@common/bridge/messages'
import { Button, Skeleton, StatePanel } from '@common/ui'
import s from './HomesPage.module.css'

export function HomesPage() {
  const q = useHomes()
  const go = useNavigate()
  const picked = useLocation().state === 'pick'
  const homes = q.data
  const open = (id: string) => `/homes/${id}/events`
  // 한 곳뿐이면 고르지 않는다. 위 막대에서 일부러 왔을 때는 보여 준다.
  if (homes?.length === 1 && !picked) return <Navigate to={open(homes[0].id)} replace />
  return (
    <AuthLayout step={2}>
      <div className={s.box}>
        <h1>어느 댁을 볼까요?</h1>
        {q.isPending && <Skeleton label="댁 목록을 불러오는 중" count={2} height={104} />}
        {q.isError && !homes && <StatePanel center icon="wifi" tone="danger" title={MESSAGES[codeOf(q.error)].title} actions={<Button kind="primary" icon="refresh" onClick={() => void q.refetch()}>다시 시도</Button>}>인터넷 연결을 확인해 주세요.</StatePanel>}
        {homes?.map((h) => <HomeCard key={h.id} home={h} onPick={() => void go(open(h.id))} />)}
        {homes?.length === 0 && <StatePanel center icon="home" tone="info" title="볼 수 있는 댁이 없어요">주보호자에게 초대를 부탁해 주세요.</StatePanel>}
        {!!homes?.length && <p>다음에도 위쪽 집 이름을 눌러 바꿀 수 있어요.</p>}
      </div>
    </AuthLayout>
  )
}
