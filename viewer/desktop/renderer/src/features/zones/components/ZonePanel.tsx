import type { ZoneType } from '@shared/types'
import { Button, Field } from '@common/ui'
import { cx } from '@common/utils/cx'
import { type Action, type Draft, errorsOf, TYPES } from '../model/draft'
import s from './Zones.module.css'

type Props = { draft: Draft; canEdit: boolean; canSave: boolean; dirty: boolean; saving: boolean; note: { text: string; bad: boolean } | null; act(a: Action): void; onSave(): void; onReset(): void }

export function ZonePanel({ draft, canEdit, canSave, dirty, saving, note, act, onSave, onReset }: Props) {
  const z = draft.zones.find((x) => x.id === draft.selected)
  const errors = z ? errorsOf(z) : {}
  return (
    <form
      className={s.panel} aria-label="구역 정보"
      onSubmit={(e) => {
        e.preventDefault()
        if (canSave) onSave()
      }}
    >
      <h2>구역 {draft.zones.length}개</h2>
      {draft.zones.length === 0 && <p className={s.help}>아직 구역이 없어요.{canEdit && ' 점 찍기를 눌러 그려 보세요.'}</p>}
      <div className={s.items}>
        {draft.zones.map((i) => (
          <button key={i.id} type="button" className={cx(s.item, i.id === draft.selected && s.on)} aria-pressed={i.id === draft.selected} onClick={() => act({ type: 'select', id: i.id })}>
            <span className={s.color} style={{ background: TYPES[i.type].color }} />
            <span className={s.itemText}><strong>{i.name || '이름 없음'}</strong><span>{TYPES[i.type].label} · 점 {i.points.length}개{i.closed ? ` · 높이 ${i.height || '-'} m` : ' · 그리는 중'}</span></span>
          </button>
        ))}
      </div>
      {z && (
        <fieldset disabled={!canEdit} className={s.fields}>
          <Field label="이름" error={errors.name}><input value={z.name} maxLength={60} onChange={(e) => act({ type: 'edit', patch: { name: e.target.value } })} /></Field>
          <Field label="종류">
            <select value={z.type} onChange={(e) => act({ type: 'edit', patch: { type: e.target.value as ZoneType } })}>
              {Object.entries(TYPES).map(([k, t]) => <option key={k} value={k}>{t.label}</option>)}
            </select>
          </Field>
          <Field label="높이 (m, 0~5)" error={errors.height}><input value={z.height} inputMode="decimal" onChange={(e) => act({ type: 'edit', patch: { height: e.target.value } })} /></Field>
        </fieldset>
      )}
      <p className={s.help}>구역은 화면에 표시할 때만 써요. 위험을 판단하는 기준은 바뀌지 않아요.</p>
      <div className={s.foot}>
        {!canEdit && <p className={s.help}>가족 보호자는 볼 수만 있어요. 고치는 일은 주보호자가 해요.</p>}
        {note && <p role={note.bad ? 'alert' : 'status'} className={cx(s.note, note.bad && s.bad)}>{note.text}</p>}
        {canEdit && <div className={s.buttons}><Button disabled={!dirty || saving} onClick={onReset}>취소</Button><Button kind="primary" submit disabled={!canSave} busy={saving && '저장하는 중'}>저장</Button></div>}
      </div>
    </form>
  )
}
