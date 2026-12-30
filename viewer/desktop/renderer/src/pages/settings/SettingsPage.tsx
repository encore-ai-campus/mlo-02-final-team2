import { logout, useSession } from '@features/auth'
import { SettingsList } from '@features/settings'
import s from './SettingsPage.module.css'

export function SettingsPage() {
  const name = useSession((x) => (x.session.state === 'ready' ? x.session.deviceName : ''))
  return (
    <main className={s.page}>
      <div className={s.column}>
        <h1>설정</h1>
        <SettingsList deviceName={name} onLogout={logout} />
      </div>
    </main>
  )
}
