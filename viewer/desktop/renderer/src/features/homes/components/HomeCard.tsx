import type { Home } from '@shared/types'
import { Icon, StatusDot } from '@common/ui'
import { sinceText } from '@common/utils/time'
import s from './HomeCard.module.css'

export function HomeCard({ home, onPick }: { home: Home; onPick(): void }) {
  return (
    <button type="button" className={s.card} onClick={onPick}>
      <span className={s.icon}><Icon name="home" size={28} /></span>
      <span className={s.text}>
        <strong>{home.name}</strong>
        <span className={s.sub}>
          {home.role === 'primary' ? '주보호자' : '가족 보호자'}
          <StatusDot tone={home.edge.online ? 'ok' : 'warning'}>{home.edge.online ? '집 엣지 연결됨' : `집 엣지 끊김 ${sinceText(home.edge.lastSeenAt)}`}</StatusDot>
        </span>
      </span>
      {home.openEvents > 0 && <span className={s.count}>확인할 사건 {home.openEvents}건</span>}
      <Icon name="fwd" size={20} />
    </button>
  )
}
