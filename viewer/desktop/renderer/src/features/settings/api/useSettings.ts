import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import type { Settings } from '@shared/types'
import { bridge, take } from '@common/bridge'

const KEY = ['settings']
export const paintTheme = (s: Settings) => void (document.documentElement.dataset.theme = s.theme)
export const useSettings = () => useQuery({ queryKey: KEY, queryFn: () => take(bridge.settings.get()), staleTime: Infinity })
export function useSetSettings() {
  const cache = useQueryClient()
  return useMutation({
    mutationFn: (next: Partial<Settings>) => take(bridge.settings.set(next)),
    onSuccess: (s) => {
      paintTheme(s)
      cache.setQueryData(KEY, s)
    },
  })
}
