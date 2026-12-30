import { create } from 'zustand'

/** 보는 중에 새로 온 사건. 보던 화면은 그대로 두고 알림 띠만 띄운다. */
export const useArrivals = create<{ id: string | null }>(() => ({ id: null }))
export const announce = (id: string) => useArrivals.setState({ id })
export const dismiss = () => useArrivals.setState({ id: null })
