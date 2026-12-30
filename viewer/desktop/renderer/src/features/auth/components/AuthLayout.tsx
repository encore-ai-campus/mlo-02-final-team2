import type { ReactNode } from 'react'
import { Icon, logoUrl } from '@common/ui'
import { cx } from '@common/utils/cx'
import s from './AuthLayout.module.css'

const STEPS = [
  ['QR 로그인', '폰으로 스캔하고 승인해요'],
  ['PC 승인', '주보호자가 이 PC를 허락해요'],
  ['어르신 댁 고르기', '한 곳이면 바로 열려요'],
]

export function AuthLayout({ step, children }: { step: 0 | 1 | 2; children: ReactNode }) {
  return (
    <main className={s.layout}>
      <aside className={s.side}>
        <img src={logoUrl} alt="" width={112} height={112} draggable={false} />
        <p className={s.slogan}>두 눈 부릅뜨고<br />어르신을 돌봐요</p>
        <ol aria-label="시작 순서" className={s.steps}>
          {STEPS.map(([title, note], i) => (
            <li key={title} className={cx(i <= step && s.reached, i === step && s.now)} aria-current={i === step ? 'step' : undefined}>
              <span className={s.no}>{i < step ? <Icon name="check" size={17} /> : i + 1}</span>
              <span><strong>{title}</strong><span>{note}</span></span>
            </li>
          ))}
        </ol>
      </aside>
      <section className={s.content}>{children}</section>
    </main>
  )
}
