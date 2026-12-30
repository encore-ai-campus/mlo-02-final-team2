import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import type { UpdateState } from '@shared/types'
import { bridge, take } from '@common/bridge'

export const updateKey = ['update']
export const useUpdate = () => useQuery({ queryKey: updateKey, queryFn: () => take(bridge.update.get()), staleTime: Infinity })
export function useCheckUpdate() {
  const cache = useQueryClient()
  return useMutation({ mutationFn: () => take(bridge.update.check()), onSuccess: (u: UpdateState) => cache.setQueryData(updateKey, u) })
}
export const restart = () => void bridge.update.restart()
