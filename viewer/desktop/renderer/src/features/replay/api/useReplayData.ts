import { useQuery } from '@tanstack/react-query'
import { bridge, take } from '@common/bridge'

export const replayKey = (eventId: string) => ['replay', eventId]

/** 받은 좌표는 바뀌지 않으므로 다시 읽지 않는다. */
export const useReplayData = (eventId: string, ready: boolean) =>
  useQuery({ queryKey: replayKey(eventId), queryFn: () => take(bridge.replay.load(eventId)), enabled: ready, staleTime: Infinity, gcTime: 60_000, retry: false })
