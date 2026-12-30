import { type ReactNode, useEffect, useRef } from 'react'
import { poseAt } from '@viewer/core/timeline'
import type { SkeletonView } from '@viewer/skeleton/SkeletonView'
import { Button, Icon } from '@common/ui'
import { openSkeleton, REALITY } from '../model/scenes'
import { replay, useReplay } from '../model/store'
import s from './Stage.module.css'

/** 보기 세 개를 갈아 끼우는 자리. 원본 영상은 페이지가 넣어 준다. */
export function SceneStage({ original }: { original: ReactNode }) {
  const view = useReplay((r) => r.view)
  const hasReality = useReplay((r) => !!REALITY && !!r.data?.assets)
  useEffect(() => {
    if (view === 'reality' && !hasReality) replay.fallback('이 방의 실사 자료가 없어 3D 모델링 뷰로 보여 드려요. 재생하던 시각은 그대로예요.')
  }, [view, hasReality])
  return (
    <section aria-label="사건 재생 화면" className={s.stage}>
      {view === 'original' ? original : <Scene />}
      <Notice />
    </section>
  )
}

function Notice() {
  const notice = useReplay((r) => r.notice)
  if (!notice) return null
  return (
    <div role="status" className={s.notice}>
      <Icon name="cube" size={20} />
      <span>{notice}</span>
      <button type="button" aria-label="안내 닫기" onClick={replay.closeNotice}><Icon name="x" size={18} /></button>
    </div>
  )
}

function Scene() {
  const box = useRef<HTMLDivElement>(null)
  const scene = useRef<SkeletonView | null>(null)
  const joints = useReplay((r) => r.joints)
  const unseen = useReplay((r) => !!r.data && !poseAt(r.data, r.t))

  useEffect(() => {
    const v = openSkeleton(box.current!, { onCamera: replay.moved })
    scene.current = v
    const now = useReplay.getState()
    v.setCamera(now.pose)
    v.showJoints(now.joints)
    if (now.data) void v.open(now.data)
    v.seek(now.t)
    // t는 1초에 60번 바뀌므로 React를 거치지 않고 바로 넘긴다.
    const off = useReplay.subscribe((a, b) => {
      if (a.data !== b.data && a.data) void v.open(a.data)
      if (a.t !== b.t) v.seek(a.t)
      if (a.joints !== b.joints) v.showJoints(a.joints)
      if (a.pose !== b.pose) v.setCamera(a.pose)
    })
    return () => {
      off()
      v.close()
      scene.current = null
    }
  }, [])
  const zoom = (k: number) => scene.current && replay.moved(scene.current.zoom(k))

  return (
    <>
      <div ref={box} className={s.canvas} data-testid="scene" />
      <div className={s.chip} data-at="top-left">관절 좌표로 그린 화면이에요. 실제 영상이 아니에요.</div>
      {unseen && <div className={s.gap}><Icon name="off" />이 구간은 자세를 추정할 수 없어요.</div>}
      <button type="button" className={s.chip} data-at="top-right" aria-pressed={joints} onClick={replay.toggleJoints}><Icon name="bones" size={19} />{joints ? '관절 끄기' : '관절 보기'}</button>
      <div className={s.chip} data-at="bottom-left">끌어서 돌리기 · 휠로 확대</div>
      <div className={s.zoom}>
        <Button aria-label="확대" icon="plus" kind="ghost" onClick={() => zoom(0.8)} />
        <Button aria-label="축소" icon="minus" kind="ghost" onClick={() => zoom(1.25)} />
        <Button aria-label="처음 시점으로" icon="reset" kind="ghost" onClick={replay.resetPose} />
      </div>
    </>
  )
}
