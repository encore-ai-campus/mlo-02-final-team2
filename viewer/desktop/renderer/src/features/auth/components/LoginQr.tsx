import { useQr } from '@common/bridge/useQr'
import { Button, QrBox, Skeleton, StatePanel } from '@common/ui'
import s from './Auth.module.css'

const ENDED = {
  expired: { icon: 'clock', tone: 'warning', title: 'QR이 만료됐어요', body: 'QR은 2분 동안만 쓸 수 있어요.', action: '새 QR 받기' },
  denied: { icon: 'block', tone: 'danger', title: '폰에서 로그인을 거부했어요', body: '내가 거부한 게 아니면 앱의 기기 목록을 확인해 주세요.', action: '다시 로그인' },
  failed: { icon: 'wifi', tone: 'danger', title: '연결할 수 없어요', body: '인터넷 연결을 확인해 주세요.', action: '다시 시도' },
} as const

export function LoginQr() {
  const { state, renew } = useQr('login')
  const ended = state.phase === 'ended' && state.outcome !== 'approved' ? ENDED[state.outcome] : null
  if (ended) {
    return (
      <StatePanel center icon={ended.icon} tone={ended.tone} title={ended.title} actions={<Button kind="primary" icon="refresh" onClick={renew}>{ended.action}</Button>}>
        {ended.body}
      </StatePanel>
    )
  }
  return (
    <div className={s.stack}>
      <h1 className={s.title}>폰으로 QR을 스캔해<br />로그인하세요</h1>
      <div className={s.qr}>
        {state.phase === 'open' ? <QrBox {...state.ticket} size={256} /> : <div className={s.wait}><Skeleton label="QR을 만드는 중" count={1} height={298} /></div>}
      </div>
      <p className={s.help}>뷰엉이 앱에서 <strong>설정 → PC 로그인 승인</strong>을 열어 주세요.<br />이 화면에서는 비밀번호를 묻지 않아요.</p>
    </div>
  )
}
