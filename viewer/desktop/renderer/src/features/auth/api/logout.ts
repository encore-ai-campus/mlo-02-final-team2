import { bridge } from '@common/bridge'

export const logout = () => void bridge.session.logout()
