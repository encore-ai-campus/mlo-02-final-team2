import { useCallback, useEffect, useState } from 'react'
import type { ErrorCode, OriginalClip } from '@shared/types'
import { bridge } from '@common/bridge'

type State = { phase: 'loading' } | { phase: 'open'; clip: OriginalClip } | { phase: 'failed'; code: ErrorCode }

/** 화면을 떠나면 메인이 풀린 영상을 메모리에서 지운다. */
export function useOriginal(eventId: string) {
  const [state, setState] = useState<State>({ phase: 'loading' })
  const [round, setRound] = useState(0)
  useEffect(() => {
    let alive = true
    setState({ phase: 'loading' })
    void bridge.original.open(eventId).then((r) => {
      if (alive) setState(r.ok ? { phase: 'open', clip: r.data } : { phase: 'failed', code: r.code })
    })
    return () => {
      alive = false
      void bridge.original.close()
    }
  }, [eventId, round])
  return { state, retry: useCallback(() => setRound((n) => n + 1), []) }
}
