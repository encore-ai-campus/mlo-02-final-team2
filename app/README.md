# app: 보호자 모바일 앱

[← 전체 README](../README.md)

위험 알림을 받고, 3D와 원본 20초로 확인하고, 피드백을 보내는 앱이다. 로그인·키·3D 뷰는 서정길이 함께 만든다.

- **담당:** 파트 5 · 류지예
- **실행 환경:** TypeScript · React Native · 알림 서비스는 Python

## 아키텍처

![파트 5 알림·보호자 앱 상세 아키텍처](../docs/images/architecture/08-part5-app.png)

파트 5 알림·보호자 앱 상세 아키텍처

![기획서 시안: 긴급 알림, 3D 모델링 뷰와 호출, 피드백](../docs/images/concept/mobile-app.jpg)

기획서 시안: 긴급 알림, 3D 모델링 뷰와 호출, 피드백

## 지키는 기준

- 엣지 판정부터 폰 수신까지 3초 이내가 목표다. 설명과 재생 자료는 기다리지 않고 나중에 갱신한다.
- 사건 화면 하나에서 확인부터 판단까지 끝낸다. 3D 모델링 뷰와 원본은 같은 시각을 유지하며 전환한다.
- 원본은 폰에서만 복호화해 재생하고, 화면을 닫으면 임시 파일을 지운다.
- 준비 중, 관측 불가, 불러오기 실패를 색과 문구로 구분하고 빈 화면으로 두지 않는다.
- 큰 글씨, 큰 버튼, 짧은 문장을 쓴다. Android를 먼저 시연한다.

## 기술 스택

| 구분 | 사용 기술 | 쓰는 곳 |
|---|---|---|
| 언어 | TypeScript 7.1 (앱), Python 3.12 (알림 서비스) | app/, services/notify |
| 앱 틀 | Expo SDK 58, React Native 0.88, React 19 | Android 먼저 |
| 화면 이동 | Expo Router | 알림에서 사건 화면으로 바로 이동 |
| 푸시 | expo-notifications + FCM | 긴급 알림 채널 분리 |
| 서버 연결 | REST, WebSocket(Redis로 전달), TanStack Query(제안) | 목록·상세, 설명 후갱신 |
| 3D 모델링 뷰 | react-native-webview 14 + viewer 코어 | 20초 관절 재생 |
| 원본 20초 | expo-video | 복호화한 임시 파일 재생 후 삭제 |
| 로그인·키 | OIDC + PKCE, expo-secure-store | 토큰과 개인키 보관 |
| QR·전화 | expo-camera, 전화 앱 연결 | 엣지·PC QR, 119·가족 호출 |
| 알림 서비스 | FastAPI, FCM 서버 SDK | 긴급 우선, 중복 억제, 수신자 조회 |

## 폴더 구조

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

## 다른 파트와 주고받는 것

| 방향 | 내용 | 상대·형식 |
|---|---|---|
| 받음 | 최초 알림, 갱신 | FCM, WebSocket |
| 받음 | 20초 좌표, 암호문, 감싼 키 | GET /replay |
| 나감 | 피드백 | feedback.v1 |
| 주고받음 | 가구, 기기, 연락처, 설정 | 계정 서버 API |
| 사용 | 3D 모델링 뷰 화면 | viewer/core |

**관련 README:** [services/notify/](../services/notify/README.md) · [services/replay/](../services/replay/README.md) · [account/](../account/README.md) · [viewer/](../viewer/README.md) · [schemas/](../schemas/README.md)

---

이전: [account/](../account/README.md) · 다음: [viewer/](../viewer/README.md)
