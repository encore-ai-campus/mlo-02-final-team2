import { CAMERAS, ROOM } from '@viewer/core/room'
import { poseAt } from '@viewer/core/timeline'
import type { ReplayData } from '@viewer/core/types'
import { cx } from '@common/utils/cx'
import { replay, useReplay } from '../model/store'
import s from './FloorPlan.module.css'

// 방의 긴 쪽(y)을 가로로 둔다.
const S = 36
const PAD = 6
const X = (y: number) => (y - ROOM.y[0]) * S + PAD
const Y = (x: number) => (x - ROOM.x[0]) * S + PAD
const [W, H] = [X(ROOM.y[1]) + PAD, Y(ROOM.x[1]) + PAD]

/** 사건 직후에 있던 자리 */
function spotOf(data: ReplayData | null): [number, number] | null {
  const seen = data && poseAt(data, Math.min(data.eventAt + 1, data.duration))?.filter((j) => j !== null)
  if (!seen?.length) return null
  const avg = (k: 'x' | 'y') => seen.reduce((n, j) => n + j[k], 0) / seen.length
  return [avg('x'), avg('y')]
}

export function FloorPlan({ covered }: { covered: number | null }) {
  const cameraNo = useReplay((r) => r.cameraNo)
  const spot = useReplay((r) => r.data)
  const p = spotOf(spot)
  return (
    <>
      <div className={s.plan} style={{ aspectRatio: `${W} / ${H}` }}>
        <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="방 평면도. 카메라 세 대와 사건이 난 자리">
          <clipPath id="plan-room"><rect x={PAD} y={PAD} width={W - 2 * PAD} height={H - 2 * PAD} /></clipPath>
          <rect className={s.wall} x={PAD} y={PAD} width={W - 2 * PAD} height={H - 2 * PAD} />
          {ROOM.tables.map((t) => (
            <g key={t.y} className={s.furniture}>
              {t.chairs.map((a) => <rect key={a} x={X(t.y + 0.72 * Math.sin(a)) - 7} y={Y(t.x + 0.72 * Math.cos(a)) - 7} width={14} height={14} rx={4} />)}
              <circle cx={X(t.y)} cy={Y(t.x)} r={15} />
            </g>
          ))}
          <g clipPath="url(#plan-room)">
            {CAMERAS.filter((c) => c.no !== covered).map((c) => {
              const at = (d: number) => `${X(c.y) + 128 * Math.cos(c.yaw + d)} ${Y(c.x) + 128 * Math.sin(c.yaw + d)}`
              return <path key={c.no} className={cx(s.cone, c.no === cameraNo && s.lit)} d={`M${X(c.y)} ${Y(c.x)}L${at(-0.55)}A128 128 0 0 1 ${at(0.55)}z`} />
            })}
          </g>
          {p && <g className={s.spot}><circle cx={X(p[1])} cy={Y(p[0])} r={13} opacity={0.2} /><circle cx={X(p[1])} cy={Y(p[0])} r={5.5} /></g>}
        </svg>
        {CAMERAS.map((c) => (
          <button
            key={c.no} type="button" className={cx(s.cam, c.no === cameraNo && s.on, c.no === covered && s.covered)} aria-pressed={c.no === cameraNo}
            aria-label={`카메라 ${c.no} 자리에서 보기${c.no === covered ? '. 사건 때 가려져 있었어요' : ''}`}
            style={{ left: `${(X(c.y) / W) * 100}%`, top: `${(Y(c.x) / H) * 100}%` }} onClick={() => replay.toCamera(c.no)}
          >{c.no}</button>
        ))}
      </div>
      <p className={s.help}>{covered ? `카메라 ${covered}는 사건 때 가려져 있었어요. ` : ''}번호를 누르면 그 카메라 자리에서 봐요.</p>
    </>
  )
}
