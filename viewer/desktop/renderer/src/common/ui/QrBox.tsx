import { useEffect, useMemo, useState } from 'react'
import { encode } from 'uqr'
import { leftText } from '../utils/time'
import s from './QrBox.module.css'

type Props = { content: string; expiresAt: number; size: number }
const LIFE = 120_000

/** QR과 남은 시간. 어두운 화면에서도 폰이 읽을 수 있게 흰 바탕을 지킨다. */
export function QrBox({ content, expiresAt, size }: Props) {
  const qr = useMemo(() => encode(content, { ecc: 'M', border: 0 }), [content])
  const [now, setNow] = useState(Date.now)
  useEffect(() => {
    const id = setInterval(() => setNow(Date.now()), 250)
    return () => clearInterval(id)
  }, [])
  const left = Math.max(0, expiresAt - now)
  const path = qr.data.flatMap((row, y) => row.map((on, x) => (on ? `M${x} ${y}h1v1h-1z` : ''))).join('')
  return (
    <div className={s.box} style={{ width: size + 42 }}>
      <div className={s.frame}>
        <svg width={size} height={size} viewBox={`0 0 ${qr.size} ${qr.size}`} shapeRendering="crispEdges" role="img" aria-label="폰으로 스캔할 QR 코드"><path d={path} fill="#14213d" /></svg>
      </div>
      <div className={s.time}><span>남은 시간</span><strong>{leftText(left)}</strong></div>
      <div className={s.track}><div style={{ width: `${Math.min(100, (left / LIFE) * 100)}%` }} /></div>
    </div>
  )
}
