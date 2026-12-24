# 뷰엉이 보호자 앱

React Native + Expo + TypeScript 로컬 프로토타입이다. 실행 명령은 상위 폴더에서 사용한다.

- `npm run mock`: 개발 API
- `npm run web`: 브라우저 미리보기
- `npm run android`: 실행 중인 Android 에뮬레이터 연결
- `npm run check`: 타입 검사와 API 시나리오 시험

[상세 실행·범위·검증 기록](../docs/local-app-environment.md)을 따른다. 현재 API와 샘플은 모의 데이터이며 팀의 공식 계약이나 실제 푸시가 아니다. API 연결은 `src/services/api.ts`에서 관리한다. 클라이언트 환경 변수에는 비밀키를 넣지 않는다.

푸시 알림(FCM + notifee)은 `src/notifications/`에 있다. Expo Go·웹에서는 실제 푸시가 꺼지고 화면 아래 "모의 알림 누르기"로 같은 흐름을 시험한다. 실제 수신은 `google-services.json`을 넣고 개발 빌드로 실행한다. [구현 기록](../docs/push-implementation_2026-12-17.md)
