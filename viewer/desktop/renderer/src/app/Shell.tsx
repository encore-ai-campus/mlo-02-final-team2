import { lazy, Suspense } from 'react'
import { Navigate, Outlet, useLocation } from 'react-router'
import { useSession } from '@features/auth'
import { UpdateNotice } from '@features/settings'
import { useOnline } from '@common/bridge/online'
import { Icon, logoUrl, StatePanel } from '@common/ui'
import { TitleBar } from './TitleBar'
import s from './Shell.module.css'

// 정식판에는 시험 메뉴 코드가 들어가지 않는다.
const TrialMenu = __FAKE__ ? lazy(() => import('./TrialMenu')) : null

/** 창 전체의 틀. 로그인 상태에 맞는 화면으로만 보낸다. */
export function Shell() {
  const session = useSession((x) => x.session)
  const online = useOnline((x) => x.online)
  const { pathname } = useLocation()
  const trial = TrialMenu && <Suspense><TrialMenu /></Suspense>

  if (session.state === 'starting') {
    return (
      <div className={s.shell}>
        <TitleBar trial={trial} />
        <main className={s.splash}>
          {session.offline ? <StatePanel center icon="wifi" tone="danger" title="연결할 수 없어요">인터넷 연결을 확인해 주세요. 이어지면 저절로 열려요.</StatePanel> : <img src={logoUrl} alt="뷰엉이를 여는 중" width={112} height={112} />}
        </main>
      </div>
    )
  }
  const only = session.state === 'signedOut' ? '/login' : session.state === 'pending' ? '/approve' : null
  if (only && pathname !== only) return <Navigate to={only} replace />
  if (!only && (pathname === '/login' || pathname === '/approve')) return <Navigate to="/homes" replace />
  return (
    <div className={s.shell}>
      <TitleBar trial={trial} />
      {!online && <div role="alert" className={s.offline}><Icon name="wifi" size={18} />연결이 끊겼어요. 지금 보이는 내용은 예전 것일 수 있어요.</div>}
      <Outlet />
      {session.state === 'ready' && <UpdateNotice />}
    </div>
  )
}
