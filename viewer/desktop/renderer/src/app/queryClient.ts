import { QueryClient } from '@tanstack/react-query'

// 재시도는 메인이 맡는다. 화면이 또 하면 횟수가 곱해진다.
export const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: false, refetchOnWindowFocus: false, refetchOnReconnect: false, networkMode: 'always' }, mutations: { networkMode: 'always' } },
})
