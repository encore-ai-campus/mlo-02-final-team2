import type { Api } from './api'
import { server } from './server'

// 더미와 진짜를 고르는 단 한 곳. 서버가 생긴 업무는 { ...fake, account: server.account }처럼 하나씩 바꾼다.
export const api: Api = __FAKE__ ? (await import('../../fake')).createFake() : server
