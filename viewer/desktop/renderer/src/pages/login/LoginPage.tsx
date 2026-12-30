import { useState } from 'react'
import { AuthLayout, LoginQr, useSession } from '@features/auth'
import { Button, StatePanel } from '@common/ui'

export function LoginPage() {
  const blocked = useSession((s) => s.session.state === 'signedOut' && s.session.reason === 'blocked')
  const [read, setRead] = useState(false)
  return (
    <AuthLayout step={0}>
      {blocked && !read
        ? <StatePanel center icon="lock" tone="danger" title="이 기기는 사용이 차단됐어요" actions={<Button onClick={() => setRead(true)}>로그인 화면으로</Button>}>이 PC에 있던 열쇠와 자료를 지웠어요. 주보호자에게 문의해 주세요.</StatePanel>
        : <LoginQr />}
    </AuthLayout>
  )
}
