# app: 보호자 모바일 앱

위험 알림을 받고, 3D와 원본 20초로 확인하고, 피드백을 보내는 앱이다. 로그인·키·3D 뷰는 서정길이 함께 만든다.

- 담당: 파트 5 · 류지예
- 기술: TypeScript, Expo, React Native, Expo Router

## 폴더

| 폴더 | 내용 |
|---|---|
| `src/app/` | 화면 경로(알림, 사건, 설정) |
| `src/features/events/` | 목록, 상세, 자료 상태 |
| `src/features/feedback/` | 위험·오탐·판단 불가·미탐 |
| `src/features/call/` | 119·가족 호출 |
| `src/features/household/` | 초대, 연락처, 알림 설정, 기기 |
| `src/features/auth/` | 로그인, MFA, QR 승인 |
| `src/api/` | API 클라이언트 |
| `src/store/` | 상태 |
| `src/crypto/` | 키 생성, 클립 복호화 |
| `src/ui/` | 색·글자·버튼 공통 요소 |
| `mock/` | 모의 API와 샘플 사건 |
