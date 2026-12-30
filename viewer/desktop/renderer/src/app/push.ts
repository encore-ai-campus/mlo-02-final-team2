import { announce, dismiss } from '@features/events'
import { useSession } from '@features/auth'
import { replayKey } from '@features/replay'
import { updateKey } from '@features/settings'
import { bridge } from '@common/bridge'
import { useOnline } from '@common/bridge/online'
import type { Session } from '@shared/types'
import { queryClient } from './queryClient'

function apply(session: Session): void {
  // 로그아웃하면 화면에 남은 자료도 비운다.
  if (session.state === 'signedOut') {
    queryClient.clear()
    dismiss()
  }
  useSession.setState({ session })
}

/** 메인이 먼저 알리는 것을 한곳에서 받아 알맞은 상태로 옮긴다. */
export async function listen(): Promise<void> {
  bridge.onPush((p) => {
    if (p.type === 'session') apply(p.session)
    else if (p.type === 'update') queryClient.setQueryData(updateKey, p.update)
    else if (p.type === 'online') {
      useOnline.setState({ online: p.online })
      if (p.online) void queryClient.invalidateQueries({ predicate: (q) => q.queryKey[0] !== 'zones' && q.queryKey[0] !== 'replay' })
    } else if (p.type === 'event') {
      if (p.isNew) announce(p.eventId)
      void queryClient.invalidateQueries({ queryKey: ['events'] })
      void queryClient.invalidateQueries({ queryKey: ['homes'] })
      if (!queryClient.getQueryData(replayKey(p.eventId))) void queryClient.invalidateQueries({ queryKey: replayKey(p.eventId) })
    }
  })
  const now = await bridge.session.get()
  if (now.ok) apply(now.data)
}
