import { useQuery } from '@tanstack/react-query'
import { bridge, take } from '@common/bridge'
import { useOnline } from '@common/bridge/online'

export const eventsKey = (homeId: string) => ['events', homeId]

/** 새 사건은 메인이 알려 준다. 알림이 끊긴 동안에만 30초마다 묻는다. */
export function useEvents(homeId: string) {
  const online = useOnline((s) => s.online)
  return useQuery({ queryKey: eventsKey(homeId), queryFn: () => take(bridge.events.list(homeId)), refetchInterval: online ? false : 30_000 })
}
