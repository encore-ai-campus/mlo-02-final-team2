const f = (o: Intl.DateTimeFormatOptions) => new Intl.DateTimeFormat('ko-KR', o)
const clock = f({ hour: 'numeric', minute: '2-digit' })
const seconds = f({ hour: 'numeric', minute: '2-digit', second: '2-digit' })
const day = f({ month: 'long', day: 'numeric' })
const dayWeek = f({ month: 'long', day: 'numeric', weekday: 'long' })
const midnight = (ms: number) => new Date(ms).setHours(0, 0, 0, 0)

export const clockText = (ms: number) => clock.format(ms)
export const secondsText = (ms: number) => seconds.format(ms)
export const dateText = (ms: number) => day.format(ms)

function nearDay(ms: number, now: number): string | null {
  const days = Math.round((midnight(now) - midnight(ms)) / 86_400_000)
  return days === 0 ? '오늘' : days === 1 ? '어제' : null
}
export const dayTitle = (ms: number, now = Date.now()) => [nearDay(ms, now), dayWeek.format(ms)].filter(Boolean).join(' · ')
export const dayAndSeconds = (ms: number, now = Date.now()) => `${nearDay(ms, now) ?? dateText(ms)} ${secondsText(ms)}`
export const dayKey = (ms: number) => String(midnight(ms))

export function sinceText(ms: number, now = Date.now()): string {
  const m = Math.max(1, Math.round((now - ms) / 60_000))
  return m < 60 ? `${m}분` : m < 1440 ? `${Math.round(m / 60)}시간` : `${Math.round(m / 1440)}일`
}
export const leftText = (ms: number) => {
  const s = Math.max(0, Math.ceil(ms / 1000))
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`
}
