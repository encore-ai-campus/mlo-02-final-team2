import { useQuery } from '@tanstack/react-query'
import { bridge, take } from '@common/bridge'

export const useHomes = () => useQuery({ queryKey: ['homes'], queryFn: () => take(bridge.homes.list()) })
export const useHome = (id: string | undefined) => useHomes().data?.find((h) => h.id === id)
