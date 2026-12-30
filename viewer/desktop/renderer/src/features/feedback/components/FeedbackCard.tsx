import type { FeedbackKind } from '@shared/types'
import { Button, Card, type IconName } from '@common/ui'
import { cx } from '@common/utils/cx'
import { useFeedback } from '../api/useFeedback'
import s from './FeedbackCard.module.css'

const ANSWERS: { value: FeedbackKind; label: string; icon: IconName }[] = [
  { value: 'danger', label: '위험이 맞았어요', icon: 'check' },
  { value: 'false_alarm', label: '위험이 아니었어요', icon: 'x' },
  { value: 'unsure', label: '잘 모르겠어요', icon: 'q' },
]

export function FeedbackCard({ eventId, answer, onSaved }: { eventId: string; answer: FeedbackKind | null; onSaved(): void }) {
  const m = useFeedback(eventId, onSaved)
  // 저장이 끝나기 전에는 고른 것을 저장된 것처럼 보이지 않는다.
  const shown = m.isSuccess ? m.variables : answer
  return (
    <Card title="실제로 위험했나요?">
      <div className={s.list}>
        {ANSWERS.map((a) => (
          <Button key={a.value} icon={a.icon} aria-pressed={shown === a.value} busy={m.isPending && m.variables === a.value && '저장하는 중'} disabled={m.isPending} className={cx(s.answer, shown === a.value && s.on)} onClick={() => m.mutate(a.value)}>
            {a.label}
          </Button>
        ))}
      </div>
      {m.isError
        ? <p role="alert" className={s.error}>저장하지 못했어요. 다시 눌러 주세요.</p>
        : <p role="status" className={s.note}>{shown ? '답변을 저장했어요. 다시 눌러 바꿀 수 있어요.' : '답변은 감지를 더 정확하게 만드는 데 써요.'}</p>}
    </Card>
  )
}
