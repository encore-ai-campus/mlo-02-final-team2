import { useMutation } from '@tanstack/react-query'
import type { FeedbackKind } from '@shared/types'
import { bridge, take } from '@common/bridge'

export const useFeedback = (eventId: string, onSaved: () => void) =>
  useMutation({ mutationFn: (answer: FeedbackKind) => take(bridge.feedback.send(eventId, answer)), onSuccess: onSaved })
