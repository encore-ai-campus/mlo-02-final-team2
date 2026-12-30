import { Button } from '@common/ui'
import { logout } from '../api/logout'
import s from './Auth.module.css'

export function ApproveWait({ code }: { code: string | null }) {
  return (
    <div className={s.stack}>
      <h1 className={s.title}>주보호자의 승인을<br />기다리고 있어요</h1>
      {code && <p className={s.code} aria-label={`확인 숫자 ${[...code].join(' ')}`}>{code.slice(0, 3)} {code.slice(3)}</p>}
      <p className={s.lead}>주보호자 폰에 뜬 숫자와 같은지 확인해 주세요.<br />승인되면 자동으로 다음 화면으로 넘어가요.</p>
      <p className={s.note}>승인 전에는 원본 영상을 볼 수 없어요.</p>
      <Button onClick={logout}>로그아웃</Button>
    </div>
  )
}
