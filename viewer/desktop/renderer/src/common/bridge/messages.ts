import type { ErrorCode } from '@shared/types'

/** 화면 문구는 이 표에서만 고른다. 코드나 서버 원문은 보여 주지 않는다. */
export const MESSAGES: Record<ErrorCode, { title: string; body: string }> = {
  unauthorized: { title: '다시 로그인해 주세요', body: '로그인 시간이 지났어요.' },
  insufficient_user_authentication: { title: '본인 확인이 한 번 더 필요해요', body: '원본 영상을 안전하게 열기 위한 확인이에요.' },
  forbidden: { title: '이 댁을 볼 권한이 없어요', body: '주보호자에게 권한을 확인해 주세요.' },
  device_blocked: { title: '이 기기는 사용이 차단됐어요', body: '주보호자에게 문의해 주세요.' },
  user_suspended: { title: '계정이 정지됐어요', body: '고객센터에 문의해 주세요.' },
  not_found: { title: '찾을 수 없어요', body: '이미 지워졌거나 없는 항목이에요.' },
  version_conflict: { title: '다른 기기에서 먼저 바뀌었어요', body: '최신 내용을 보고 다시 저장해 주세요.' },
  schema_error: { title: '입력한 값을 확인해 주세요', body: '빠졌거나 범위를 벗어난 값이 있어요.' },
  rate_limited: { title: '잠시 뒤 다시 시도해 주세요', body: '짧은 시간에 요청이 많았어요.' },
  unavailable: { title: '연결할 수 없어요', body: '바뀐 내용은 저장되지 않았어요. 인터넷 연결을 확인해 주세요.' },
  not_ready: { title: '자료가 아직 도착하지 않았어요', body: '집 엣지가 보내는 중이에요. 도착하면 여기에서 알려 드려요.' },
  expired: { title: '볼 수 있는 기간이 지났어요', body: '원본 영상은 30일이 지나면 지워져요.' },
  no_key: { title: '이 PC에서는 열 수 없어요', body: '이 PC를 승인하기 전의 사건이에요.' },
  broken_data: { title: '자료를 열 수 없어요', body: '받은 자료가 온전하지 않아요. 다시 불러와 주세요.' },
  cancelled: { title: '취소했어요', body: '다시 시도할 수 있어요.' },
  bad_request: { title: '문제가 생겼어요', body: '잠시 뒤 다시 시도해 주세요.' },
  unknown: { title: '문제가 생겼어요', body: '잠시 뒤 다시 시도해 주세요.' },
}
