import type { EventGrade, EventItem, FeedbackKind } from '@shared/types'
import type { IconName, Tone } from '@common/ui'

export const GRADES: Record<EventGrade, { label: string; tone: Tone; icon?: IconName }> = {
  urgent: { label: '긴급', tone: 'danger', icon: 'warn' },
  caution: { label: '주의', tone: 'warning' },
  info: { label: '정보', tone: 'info' },
}
export const ANSWERS: Record<FeedbackKind, string> = { danger: '위험이 맞았어요', false_alarm: '위험이 아니었어요', unsure: '잘 모르겠어요' }

export const answerText = (e: EventItem) =>
  e.feedback ? ANSWERS[e.feedback] : e.grade === 'urgent' ? '답변을 기다려요' : '답할 필요 없음'
