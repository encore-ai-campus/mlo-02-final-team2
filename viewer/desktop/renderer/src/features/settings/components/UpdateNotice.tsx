import { useState } from 'react'
import { Button, Icon } from '@common/ui'
import { restart, useUpdate } from '../api/useUpdate'
import s from './UpdateNotice.module.css'

export function UpdateNotice() {
  const update = useUpdate().data
  const [later, setLater] = useState<string | null>(null)
  if (update?.state !== 'ready' || later === update.version) return null
  return (
    <div role="status" className={s.notice}>
      <Icon name="dl" size={22} />
      <div><strong>새 버전을 받아 뒀어요</strong><p>다시 켜면 적용돼요.</p></div>
      <Button onClick={() => setLater(update.version)}>나중에</Button>
      <Button kind="primary" onClick={restart}>지금 다시 켜기</Button>
    </div>
  )
}
