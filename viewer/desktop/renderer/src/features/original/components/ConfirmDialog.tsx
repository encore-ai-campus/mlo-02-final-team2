import { useQr } from '@common/bridge/useQr'
import { Button, Dialog, QrBox, Skeleton } from '@common/ui'
import s from './Original.module.css'

const ENDED = { expired: 'QR이 만료됐어요. 새로 받아 주세요.', denied: '폰에서 확인을 거부했어요.', failed: '연결할 수 없어요. 인터넷 연결을 확인해 주세요.', approved: '확인했어요. 원본을 여는 중이에요.' }

export function ConfirmDialog({ onApproved, onClose }: { onApproved(): void; onClose(): void }) {
  const { state, renew } = useQr('confirm', onApproved)
  return (
    <Dialog title="본인 확인을 한 번 더 해 주세요" onClose={onClose}>
      <div className={s.confirm}>
        <div className={s.qr}>
          {state.phase === 'open' ? <QrBox {...state.ticket} size={168} /> : state.phase === 'loading' ? <Skeleton label="QR을 만드는 중" count={1} height={210} /> : <p role="alert">{ENDED[state.outcome]}</p>}
        </div>
        <div>
          <p>원본 영상을 열려면 확인이 필요해요. 폰의 뷰엉이 앱으로 QR을 스캔하고 승인해 주세요.</p>
          <div className={s.actions}>
            {state.phase === 'ended' && state.outcome !== 'approved' && <Button kind="primary" icon="refresh" onClick={renew}>새 QR 받기</Button>}
            <Button onClick={onClose}>취소</Button>
          </div>
        </div>
      </div>
    </Dialog>
  )
}
