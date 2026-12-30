import { useParams } from 'react-router'
import { useHome } from '@features/homes'
import { useZones, ZoneEditor } from '@features/zones'
import { codeOf } from '@common/bridge'
import { MESSAGES } from '@common/bridge/messages'
import { Button, Skeleton, StatePanel } from '@common/ui'
import s from './ZonesPage.module.css'

export function ZonesPage() {
  const { homeId = '' } = useParams()
  const home = useHome(homeId)
  const q = useZones(homeId)
  if (q.data && home) return <ZoneEditor key={homeId} homeId={homeId} loaded={q.data} canEdit={home.role === 'primary'} />
  return (
    <main className={s.wait}>
      {q.isError
        ? <StatePanel center icon="wifi" tone="danger" title={MESSAGES[codeOf(q.error)].title} actions={<Button kind="primary" icon="refresh" busy={q.isFetching && '불러오는 중'} onClick={() => void q.refetch()}>다시 시도</Button>}>구역을 불러오지 못했어요.</StatePanel>
        : <div className={s.bar}><Skeleton label="구역을 불러오는 중" count={1} height={320} /></div>}
    </main>
  )
}
