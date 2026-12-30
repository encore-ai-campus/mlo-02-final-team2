import { QueryClientProvider } from '@tanstack/react-query'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { RouterProvider } from 'react-router/dom'
import { paintTheme } from '@features/settings'
import { bridge } from '@common/bridge'
import '@common/styles/base.css'
import { listen } from './push'
import { queryClient } from './queryClient'
import { router } from './router'

// 밝기를 먼저 칠해 첫 화면이 번쩍이지 않게 한다.
const settings = await bridge.settings.get()
if (settings.ok) paintTheme(settings.data)
await listen()

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <RouterProvider router={router} />
    </QueryClientProvider>
  </StrictMode>,
)
