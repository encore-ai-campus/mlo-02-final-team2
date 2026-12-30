import type { ReactNode } from 'react'

const PATHS = {
  play: <><path d="M7 4.5v15l12-7.5z" fill="currentColor"/></>,
  pause: <><path d="M8 5v14M16 5v14" strokeWidth="3"/></>,
  cube: <><path d="M12 3l8 4.5v9L12 21l-8-4.5v-9z"/><path d="M4 7.5l8 4.5 8-4.5M12 12v9"/></>,
  eye: <><path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z"/><circle cx="12" cy="12" r="3"/></>,
  film: <><rect x="3" y="5" width="18" height="14" rx="2"/><path d="M7 5v14M17 5v14M3 12h4M17 12h4"/></>,
  lock: <><rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/></>,
  back: <><path d="M15 5l-7 7 7 7"/></>,
  fwd: <><path d="M9 5l7 7-7 7"/></>,
  down: <><path d="M6 9l6 6 6-6"/></>,
  target: <><circle cx="12" cy="12" r="7"/><path d="M12 2v4M12 18v4M2 12h4M18 12h4"/></>,
  reset: <><path d="M4 12a8 8 0 1 0 2.5-5.8"/><path d="M4 4v4.5h4.5"/></>,
  plus: <><path d="M12 5v14M5 12h14"/></>,
  minus: <><path d="M5 12h14"/></>,
  x: <><path d="M6 6l12 12M18 6L6 18"/></>,
  check: <><path d="M5 12.5l4.5 4.5L19 7.5"/></>,
  q: <><path d="M9 9.2a3 3 0 1 1 4.4 2.7c-.9.5-1.4 1-1.4 2"/><path d="M12 17.4v.1" strokeWidth="2.6"/></>,
  warn: <><path d="M12 4l9 16H3z"/><path d="M12 10v4.5M12 17.4v.1"/></>,
  cam: <><rect x="3" y="7" width="12" height="10" rx="2"/><path d="M15 11l6-3v8l-6-3z"/></>,
  off: <><path d="M3 3l18 18M8.5 7H13a2 2 0 0 1 2 2v3M15 15.5A2 2 0 0 1 13 17H5a2 2 0 0 1-2-2V9a2 2 0 0 1 1.4-1.9M15 11l6-3v8l-3-1.5"/></>,
  clock: <><circle cx="12" cy="12" r="8.5"/><path d="M12 7v5l3.5 2"/></>,
  fall: <><circle cx="17.5" cy="6" r="2.2"/><path d="M14.5 9.5L9 13l4 3-2 4M9 13l-5 1M14.5 9.5l4 3.5"/></>,
  pen: <><path d="M4 20l1-4L16 5l3 3L8 19z"/></>,
  phone: <><rect x="7" y="2.5" width="10" height="19" rx="2.2"/><path d="M11 18.5h2"/></>,
  home: <><path d="M4 11l8-7 8 7v9h-5v-6H9v6H4z"/></>,
  wifi: <><path d="M3 3l18 18M8.5 15.5a5 5 0 0 1 6 0M5 12a10 10 0 0 1 4-2.4M2 8.6A15 15 0 0 1 6 6.2M12 5c4 0 7.5 1.4 10 3.600M15 9.600a10 10 0 0 1 4 2.400M12 19v.1"/></>,
  block: <><circle cx="12" cy="12" r="8.5"/><path d="M6 6l12 12"/></>,
  dl: <><path d="M12 4v11M7 11l5 5 5-5M5 20h14"/></>,
  empty: <><path d="M4 13l2.5-8h11L20 13v6H4z"/><path d="M4 13h5l1 2.500h4l1-2.500h5"/></>,
  undo: <><path d="M9 7L4 12l5 5"/><path d="M4 12h10a5 5 0 0 1 0 10h-1"/></>,
  trash: <><path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13"/></>,
  bones: <><circle cx="12" cy="4.5" r="2"/><path d="M12 6.500v7M7 9h10M12 13.500l-3.5 7M12 13.500l3.5 7"/></>,
  refresh: <><path d="M20 11a8 8 0 0 0-14.5-3.500L4 9M4 4v5h5M4 13a8 8 0 0 0 14.5 3.500L20 15M20 20v-5h-5"/></>,
  gear: <><path d="M4 7h9M17 7h3M4 17h3M11 17h9"/><circle cx="15" cy="7" r="2"/><circle cx="9" cy="17" r="2"/></>,
} satisfies Record<string, ReactNode>

export type IconName = keyof typeof PATHS

export function Icon({ name, size = 20 }: { name: IconName; size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" style={{ flex: 'none', display: 'block' }}>
      {PATHS[name]}
    </svg>
  )
}
