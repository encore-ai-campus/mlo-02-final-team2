import type { ReactNode } from 'react'
import { Link, useMatch } from 'react-router'
import { useSession } from '@features/auth'
import { useHome } from '@features/homes'
import { Icon, logoUrl, StatusDot, Tabs } from '@common/ui'
import { cx } from '@common/utils/cx'
import s from './TitleBar.module.css'

/** 창 제목 줄을 겸한다. 최소화, 최대화, 닫기는 Windows가 오른쪽 끝에 그린다. */
export function TitleBar({ trial }: { trial: ReactNode }) {
  const session = useSession((x) => x.session)
  const homeId = useMatch('/homes/:homeId/*')?.params.homeId
  const onSettings = !!useMatch('/settings')
  return (
    <header className={s.bar}>
      <div className={s.brand}><img src={logoUrl} alt="" width={26} height={26} draggable={false} />뷰엉이</div>
      {session.state === 'ready' && homeId && <HomeNav homeId={homeId} />}
      {session.state === 'ready' && onSettings && <Link to="/homes" draggable={false} className={s.home}><Icon name="back" size={17} />사건으로 돌아가기</Link>}
      <div className={s.right}>
        {trial}
        {session.state === 'ready' && (
          <>
            {homeId && <Edge homeId={homeId} />}
            <span className={s.user}>{session.userName} · 이 PC 승인됨</span>
            <Link to="/settings" aria-label="설정" draggable={false} className={cx(s.icon, onSettings && s.on)}><Icon name="gear" size={19} /></Link>
          </>
        )}
      </div>
    </header>
  )
}

function HomeNav({ homeId }: { homeId: string }) {
  const home = useHome(homeId)
  return (
    <>
      <Link to="/homes" state="pick" draggable={false} aria-label={`${home?.name ?? ''}. 다른 댁 고르기`} className={s.home}><Icon name="home" size={17} />{home?.name ?? '댁'}<Icon name="down" size={15} /></Link>
      <Tabs label="화면" items={[{ to: `/homes/${homeId}/events`, label: '사건' }, { to: `/homes/${homeId}/zones`, label: '방 구역' }]} />
    </>
  )
}

function Edge({ homeId }: { homeId: string }) {
  const edge = useHome(homeId)?.edge
  return edge ? <StatusDot tone={edge.online ? 'ok' : 'warning'}>{edge.online ? '집 엣지 연결됨' : '집 엣지 끊김'}</StatusDot> : null
}
