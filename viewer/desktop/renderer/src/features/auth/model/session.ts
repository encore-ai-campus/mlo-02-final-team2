import { create } from 'zustand'
import type { Session } from '@shared/types'

export const useSession = create<{ session: Session }>(() => ({ session: { state: 'starting', offline: false } }))
