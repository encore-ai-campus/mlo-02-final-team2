import { useEffect } from 'react'
import { replay, useReplay } from './store'

/** 화면이 그려질 때마다 지난 시간만큼 t를 옮긴다. */
export function useClock(): void {
  const run = useReplay((s) => s.playing && !s.videoLeads)
  useEffect(() => {
    if (!run) return
    let last = performance.now()
    let id = requestAnimationFrame(function loop(now) {
      // 창이 잠들었다 깨면 한꺼번에 건너뛰지 않게 한다.
      replay.tick(Math.min(Math.max(0, now - last), 250) / 1000)
      last = now
      id = requestAnimationFrame(loop)
    })
    return () => cancelAnimationFrame(id)
  }, [run])
}
