import type { Zone, ZoneType } from '@shared/types'

export const TYPES: Record<ZoneType, { label: string; color: string; height: number }> = {
  BED: { label: '침대', color: '#1a56db', height: 0.1 },
  CHAIR: { label: '의자', color: '#0b6b60', height: 0.45 },
  DOOR: { label: '문', color: '#8a5300', height: 0 },
  DANGER: { label: '위험 구역', color: '#c8232c', height: 0 },
}
export const MAX_POINTS = 32
export const MAX_ZONES = 50

/** 고치는 중인 구역들. height는 입력하는 글자 그대로 둔다. */
export type DraftZone = Omit<Zone, 'height'> & { height: string; closed: boolean }
export type Draft = { zones: DraftZone[]; selected: string | null; past: DraftZone[][] }

export type Action =
  | { type: 'load'; zones: Zone[]; keep?: string | null }
  | { type: 'select'; id: string }
  | { type: 'start'; id: string }
  | { type: 'point'; at: [number, number] }
  | { type: 'close' }
  | { type: 'undo' }
  | { type: 'remove' }
  | { type: 'edit'; patch: Partial<Pick<DraftZone, 'name' | 'type' | 'height'>> }

export const EMPTY: Draft = { zones: [], selected: null, past: [] }
export const openOf = (d: Draft) => d.zones.find((z) => !z.closed)
const fixed = (n: number) => n.toFixed(2)

function change(d: Draft, zones: DraftZone[], selected = d.selected): Draft {
  return { zones, selected, past: [...d.past, d.zones].slice(-100) }
}

export function reduce(d: Draft, a: Action): Draft {
  const open = openOf(d)
  const patch = (id: string | null | undefined, p: Partial<DraftZone>) => d.zones.map((z) => (z.id === id ? { ...z, ...p } : z))
  switch (a.type) {
    case 'load': {
      const zones = a.zones.map((z) => ({ ...z, height: fixed(z.height), closed: true }))
      return { zones, selected: zones.some((z) => z.id === a.keep) ? a.keep! : (zones[0]?.id ?? null), past: [] }
    }
    case 'select':
      return open ? d : { ...d, selected: a.id }
    case 'start':
      if (open || d.zones.length >= MAX_ZONES) return d
      return change(d, [...d.zones, { id: a.id, name: '새 구역', type: 'BED', height: fixed(TYPES.BED.height), points: [], closed: false }], a.id)
    case 'point':
      return open && open.points.length < MAX_POINTS ? change(d, patch(open.id, { points: [...open.points, a.at] })) : d
    case 'close':
      return open && open.points.length >= 3 ? change(d, patch(open.id, { closed: true })) : d
    case 'undo': {
      const zones = d.past.at(-1)
      if (!zones) return d
      return { zones, past: d.past.slice(0, -1), selected: zones.some((z) => z.id === d.selected) ? d.selected : (zones[0]?.id ?? null) }
    }
    case 'remove': {
      const zones = d.zones.filter((z) => z.id !== d.selected)
      return zones.length === d.zones.length ? d : change(d, zones, zones[0]?.id ?? null)
    }
    case 'edit':
      return change(d, patch(d.selected, a.patch))
  }
}

const clean = (z: DraftZone): Zone => ({ id: z.id, name: z.name.trim(), type: z.type, height: Number(z.height), points: z.points })
export const toZones = (d: Draft): Zone[] => d.zones.map(clean)
export const isDirty = (d: Draft, saved: Zone[]) => !!openOf(d) || JSON.stringify(toZones(d)) !== JSON.stringify(saved.map(({ id, name, type, height, points }) => ({ id, name, type, height, points })))

export function errorsOf(z: DraftZone): { name?: string; height?: string } {
  const h = Number(z.height)
  return {
    name: !z.name.trim() ? '이름을 적어 주세요.' : z.name.length > 40 ? '40자까지 쓸 수 있어요.' : undefined,
    height: z.height.trim() === '' || !Number.isFinite(h) || h < 0 || h > 5 ? '0에서 5 사이의 숫자로 적어 주세요.' : undefined,
  }
}
export const hasError = (z: DraftZone) => Object.values(errorsOf(z)).some(Boolean)
