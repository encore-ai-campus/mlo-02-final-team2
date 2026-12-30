import type { ReactNode } from 'react'
import type { Theme } from '@shared/types'
import { Button, Icon, SegmentedControl, StatusDot } from '@common/ui'
import { useSetSettings, useSettings } from '../api/useSettings'
import { restart, useCheckUpdate, useUpdate } from '../api/useUpdate'
import s from './Settings.module.css'

const THEMES: { value: Theme; label: string }[] = [{ value: 'light', label: '밝은 화면' }, { value: 'dark', label: '어두운 화면' }]

const Group = ({ title, children }: { title: string; children: ReactNode }) => <section className={s.group}><h2>{title}</h2>{children}</section>
const Row = ({ title, note, children }: { title: string; note: string; children: ReactNode }) => (
  <div className={s.row}><div><h3>{title}</h3><p>{note}</p></div>{children}</div>
)

export function SettingsList({ deviceName, onLogout }: { deviceName: string; onLogout(): void }) {
  const settings = useSettings()
  const set = useSetSettings()
  const update = useUpdate().data
  const check = useCheckUpdate()
  const ready = update?.state === 'ready'
  return (
    <div className={s.list}>
      <Group title="화면">
        <Row title="화면 밝기" note={set.isError ? '저장하지 못했어요. 다시 골라 주세요.' : '고르면 바로 바뀌고, 다시 켜도 그대로예요.'}>
          <SegmentedControl label="화면 밝기" options={THEMES} value={settings.data?.theme ?? 'light'} onChange={(theme) => set.mutate({ theme })} />
        </Row>
      </Group>
      <Group title="이 PC">
        <Row title={deviceName} note="주보호자가 승인한 PC예요. 원본 영상을 볼 수 있어요."><StatusDot tone="ok">승인됨</StatusDot></Row>
        <Row title="로그아웃" note="이 PC의 로그인 정보를 지워요. 다시 들어올 때 폰으로 QR을 스캔해요."><Button onClick={onLogout}>로그아웃</Button></Row>
      </Group>
      <Group title="프로그램">
        <Row
          title={ready ? `새 버전 ${update.version}` : `버전 ${update?.version ?? ''}`}
          note={check.isError ? '확인하지 못했어요. 인터넷 연결을 확인해 주세요.' : ready ? '받아 뒀어요. 다시 켜면 적용돼요.' : check.isSuccess ? '최신 버전이에요.' : '새 버전이 있으면 받아 두고, 다시 켤 때 적용해요.'}
        >
          {ready ? <Button kind="primary" onClick={restart}>지금 다시 켜기</Button> : <Button icon="refresh" busy={check.isPending && '확인하는 중'} onClick={() => check.mutate()}>업데이트 확인</Button>}
        </Row>
        <Row title="원본 영상 보관" note="원본은 이 PC에 저장하지 않아요. 닫으면 바로 지워요."><span className={s.lock}><Icon name="lock" size={22} /></span></Row>
      </Group>
    </div>
  )
}
