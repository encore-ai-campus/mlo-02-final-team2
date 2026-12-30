import { create } from 'zustand'

/** 서버와 이어져 있는지. app이 메인의 알림을 받아 바꾼다. */
export const useOnline = create<{ online: boolean }>(() => ({ online: true }))
