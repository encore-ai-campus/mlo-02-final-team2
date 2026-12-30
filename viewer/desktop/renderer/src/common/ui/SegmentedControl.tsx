import { cx } from '../utils/cx'
import { Icon, type IconName } from './Icon'
import s from './SegmentedControl.module.css'

type Props<T extends string> = { label: string; value: T; options: { value: T; label: string; icon?: IconName }[]; onChange(value: T): void }

export function SegmentedControl<T extends string>({ label, value, options, onChange }: Props<T>) {
  return (
    <div role="group" aria-label={label} className={s.group}>
      {options.map((o) => (
        <button key={o.value} type="button" aria-pressed={o.value === value} className={cx(s.item, o.value === value && s.on)} onClick={() => onChange(o.value)}>
          {o.icon && <Icon name={o.icon} size={19} />}
          {o.label}
        </button>
      ))}
    </div>
  )
}
