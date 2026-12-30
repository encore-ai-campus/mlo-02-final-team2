import { ApproveWait, AuthLayout, useSession } from '@features/auth'

export function ApprovePage() {
  const code = useSession((s) => (s.session.state === 'pending' ? s.session.confirmCode : null))
  return <AuthLayout step={1}><ApproveWait code={code} /></AuthLayout>
}
