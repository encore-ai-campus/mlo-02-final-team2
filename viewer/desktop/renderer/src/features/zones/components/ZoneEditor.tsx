import { useReducer, useState } from 'react'
import { useBlocker } from 'react-router'
import type { ZoneSet } from '@shared/types'
import { codeOf } from '@common/bridge'
import { MESSAGES } from '@common/bridge/messages'
import { Button, Dialog } from '@common/ui'
import { readLatest, useSaveZones } from '../api/useZones'
import { type Action, EMPTY, hasError, isDirty, MAX_POINTS, openOf, reduce, toZones } from '../model/draft'
import { ZoneCanvas } from './ZoneCanvas'
import { ZonePanel } from './ZonePanel'
import s from './Zones.module.css'

export function ZoneEditor({ homeId, loaded, canEdit }: { homeId: string; loaded: ZoneSet; canEdit: boolean }) {
  const [saved, setSaved] = useState(loaded)
  const [draft, dispatch] = useReducer(reduce, EMPTY, (d) => reduce(d, { type: 'load', zones: loaded.zones }))
  const [latest, setLatest] = useState<ZoneSet | null>(null)
  const [note, setNote] = useState<{ text: string; bad: boolean } | null>(null)
  const m = useSaveZones(homeId)
  const open = openOf(draft)
  const dirty = isDirty(draft, saved.zones)
  const act = (a: Action) => {
    setNote(null)
    dispatch(a)
  }
  const accept = (set: ZoneSet) => {
    setSaved(set)
    setLatest(null)
    dispatch({ type: 'load', zones: set.zones, keep: draft.selected })
  }
  async function save(version = saved.version) {
    try {
      accept(await m.mutateAsync({ version, zones: toZones(draft) }))
      setNote({ text: '저장했어요.', bad: false })
    } catch (e) {
      const code = codeOf(e)
      if (code === 'version_conflict') return readLatest(homeId).then(setLatest, () => setNote({ text: MESSAGES.version_conflict.title, bad: true }))
      setNote({ text: `저장하지 못했어요. ${MESSAGES[code].body}`, bad: true })
    }
  }
  const leaving = useBlocker(({ currentLocation, nextLocation }) => dirty && currentLocation.pathname !== nextLocation.pathname && !['/login', '/approve'].includes(nextLocation.pathname))
  const hint = !canEdit ? '집에 등록된 구역이에요.'
    : !open ? '점 찍기를 누르면 새 구역을 그릴 수 있어요.'
    : open.points.length < 3 ? `바닥을 눌러 점을 찍어 주세요. 점은 3~${MAX_POINTS}개까지예요.` : '첫 점을 다시 누르면 구역이 닫혀요.'

  return (
    <main className={s.page}>
      <div className={s.left}>
        <div className={s.tools}>
          <h1>방 구역</h1>
          {canEdit && (
            <>
              <Button kind="primary" icon="pen" disabled={!!open} onClick={() => act({ type: 'start', id: crypto.randomUUID() })}>점 찍기</Button>
              {open && <Button icon="check" disabled={open.points.length < 3} onClick={() => act({ type: 'close' })}>구역 닫기</Button>}
              <Button icon="undo" disabled={!draft.past.length} onClick={() => act({ type: 'undo' })}>되돌리기</Button>
              <Button icon="trash" disabled={!draft.selected} onClick={() => act({ type: 'remove' })}>구역 지우기</Button>
            </>
          )}
        </div>
        <ZoneCanvas zones={draft.zones} selected={draft.selected} hint={hint} onPoint={(at) => act({ type: 'point', at })} onClose={() => act({ type: 'close' })} />
      </div>
      <ZonePanel
        draft={draft} canEdit={canEdit} dirty={dirty} saving={m.isPending} note={note} act={act}
        canSave={canEdit && dirty && !open && !m.isPending && !draft.zones.some(hasError)}
        onSave={() => void save()} onReset={() => act({ type: 'load', zones: saved.zones, keep: draft.selected })}
      />
      {latest && (
        <Dialog title="다른 기기에서 먼저 바뀌었어요" onClose={() => setLatest(null)}>
          <p className={s.dialogText}>저장된 구역은 지금 {latest.zones.length}개({latest.zones.map((z) => z.name).join(', ') || '없음'})이고, 내가 고친 구역은 {draft.zones.length}개예요. 어느 쪽을 쓸지 골라 주세요.</p>
          <div className={s.dialogButtons}>
            <Button onClick={() => accept(latest)}>최신 내용 쓰기</Button>
            <Button kind="primary" busy={m.isPending && '저장하는 중'} onClick={() => void save(latest.version)}>내 내용으로 저장</Button>
          </div>
        </Dialog>
      )}
      {leaving.state === 'blocked' && (
        <Dialog title="저장하지 않은 내용이 있어요" onClose={leaving.reset}>
          <p className={s.dialogText}>이 화면을 떠나면 고친 구역이 사라져요.</p>
          <div className={s.dialogButtons}><Button kind="danger" onClick={leaving.proceed}>저장하지 않고 나가기</Button><Button kind="primary" onClick={leaving.reset}>계속 고치기</Button></div>
        </Dialog>
      )}
    </main>
  )
}
