import { SegmentedControl } from '@common/ui'
import { replay, useReplay, type ViewKind } from '../model/store'

const VIEWS: { value: ViewKind; label: string; icon: 'cube' | 'eye' | 'film' }[] = [
  { value: 'skeleton', label: '3D 모델링 뷰', icon: 'cube' },
  { value: 'reality', label: '리얼리티뷰', icon: 'eye' },
  { value: 'original', label: '원본 영상', icon: 'film' },
]
export function ViewSwitch() {
  return <SegmentedControl label="보기 전환" options={VIEWS} value={useReplay((s) => s.view)} onChange={replay.show} />
}
