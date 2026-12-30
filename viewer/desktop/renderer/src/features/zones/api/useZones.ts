import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import type { ZoneSet } from '@shared/types'
import { bridge, take } from '@common/bridge'

const key = (homeId: string) => ['zones', homeId]

/** 그리는 도중에 밑바탕이 바뀌지 않게 스스로 다시 읽지 않는다. */
export const useZones = (homeId: string) =>
  useQuery({ queryKey: key(homeId), queryFn: () => take(bridge.zones.get(homeId)), staleTime: Infinity, gcTime: 0 })

export function useSaveZones(homeId: string) {
  const cache = useQueryClient()
  return useMutation({
    mutationFn: (set: ZoneSet) => take(bridge.zones.save(homeId, set)),
    onSuccess: (saved) => cache.setQueryData(key(homeId), saved),
  })
}
export const readLatest = (homeId: string) => take(bridge.zones.get(homeId))
