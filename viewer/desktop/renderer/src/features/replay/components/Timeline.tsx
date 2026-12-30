import { useMemo } from 'react'
import { gapsOf } from '@viewer/core/timeline'
import { Button } from '@common/ui'
import { secondsText } from '@common/utils/time'
import { replay, SPEEDS, useReplay } from '../model/store'
import { useClock } from '../model/useClock'
import s from './Timeline.module.css'

const near = (d: number) => (Math.abs(d) < 0.05 ? '사건 시점' : `사건 ${Math.abs(d).toFixed(1)}초 ${d < 0 ? '전' : '뒤'}`)

export function Timeline() {
  useClock()
  const { data, t, playing, speed } = useReplay()
  const gaps = useMemo(() => (data ? gapsOf(data.frames) : []), [data])
  if (!data) return null
  const pct = (sec: number) => `${(sec / data.duration) * 100}%`
  const marks = [0, 5, 15, 20].filter((m) => m <= data.duration && Math.abs(m - data.eventAt) > 2)
  return (
    <section aria-label="20초 타임라인" className={s.box}>
      <div className={s.tools}>
        <Button kind="primary" icon={playing ? 'pause' : 'play'} aria-label={playing ? '멈춤' : '재생'} onClick={replay.toggle} />
        <Button kind="ghost" icon="back" aria-label="0.1초 뒤로" onClick={() => replay.step(-1)} />
        <Button kind="ghost" icon="fwd" aria-label="0.1초 앞으로" onClick={() => replay.step(1)} />
        <strong className={s.clock} data-testid="clock">{secondsText(data.startedAt + t * 1000)}</strong>
        <span className={s.near}>{near(t - data.eventAt)}</span>
        <Button icon="target" onClick={replay.toEvent} className={s.right}>사건 시점으로</Button>
        <label className={s.speed}>속도
          <select value={speed} onChange={(e) => replay.setSpeed(Number(e.target.value))}>{SPEEDS.map((v) => <option key={v} value={v}>{v}배</option>)}</select>
        </label>
      </div>
      <div className={s.bar}>
        <div className={s.track}>
          <div className={s.done} style={{ width: pct(t) }} />
          {gaps.map((g) => <div key={g.from} className={s.gap} style={{ left: pct(g.from), width: pct(Math.min(g.to, data.duration) - g.from) }} />)}
        </div>
        <div className={s.event} style={{ left: pct(data.eventAt) }} />
        <div className={s.knob} style={{ left: pct(t) }} />
        <input type="range" aria-label="재생 위치" min={0} max={data.duration} step={0.1} value={t} aria-valuetext={near(t - data.eventAt)} onChange={(e) => replay.seek(Number(e.target.value))} />
      </div>
      <div className={s.marks}>
        {marks.map((m) => <span key={m} style={{ left: pct(m), transform: `translateX(${m === 0 ? 0 : m === data.duration ? -100 : -50}%)` }}>{`${m < data.eventAt ? '−' : '+'}${Math.abs(m - data.eventAt)}초`}</span>)}
        <span className={s.now} style={{ left: pct(data.eventAt) }}>사건 시점</span>
        {gaps.filter((g) => g.to - g.from >= 1).map((g) => {
          const mid = (g.from + Math.min(g.to, data.duration)) / 2
          return <span key={g.from} style={{ left: pct(Math.abs(mid - data.eventAt) < 2.4 ? data.eventAt + 3.2 : mid), transform: 'translateX(-50%)' }}>추정 불가</span>
        })}
      </div>
    </section>
  )
}
