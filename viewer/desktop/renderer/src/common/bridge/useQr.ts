import { useCallback, useEffect, useEffectEvent, useState } from 'react'
import type { QrOutcome, QrTicket } from '@shared/types'
import { bridge } from './index'

export type QrState = { phase: 'loading' } | { phase: 'open'; ticket: QrTicket } | { phase: 'ended'; outcome: QrOutcome }

/** QR 하나를 띄우고 폰의 답을 기다린다. 로그인과 본인 확인이 함께 쓴다. */
export function useQr(kind: 'login' | 'confirm', onApproved?: () => void) {
  const [state, setState] = useState<QrState>({ phase: 'loading' })
  const [round, setRound] = useState(0)
  const approved = useEffectEvent(() => onApproved?.())

  useEffect(() => {
    let alive = true
    setState({ phase: 'loading' })
    const off = bridge.onPush((p) => {
      if (p.type !== kind || !alive) return
      setState({ phase: 'ended', outcome: p.outcome })
      if (p.outcome === 'approved') approved()
    })
    void bridge[kind].start().then((r) => {
      if (!alive || (!r.ok && r.code === 'cancelled')) return
      setState(r.ok ? { phase: 'open', ticket: r.data } : { phase: 'ended', outcome: 'failed' })
    })
    return () => {
      alive = false
      off()
      void bridge[kind].cancel()
    }
  }, [kind, round])

  return { state, renew: useCallback(() => setRound((n) => n + 1), []) }
}
