# 보호자 앱 알림 수신 설계

> **2026-12-17 변경:** 강사·팀 지시로 수신·표시 라이브러리는 expo-notifications가 아니라 `@react-native-firebase/messaging`(FCM 수신) + notifee API(`react-native-notify-kit`, 표시·채널·탭 링킹)로 바뀌었다. 아래 본문의 expo-notifications·`getDevicePushTokenAsync()` 서술은 그에 맞춰 읽는다. 현재 절차는 [FCM 푸시 연동 구축 매뉴얼](https://claude.ai/artifact/9NT4StuzRLdVcw7rW6mSht)(export: output/manual/)을 따른다.

2026-12-15 사용자 추가 범위: UI·시각화와 함께 실제 알림 수신도 구현한다. 인증 화면 제외·대응 동작 보류는 유지한다. 목적은 선별되어 발송된 결과를 보호자가 받고 해당 사건의 시각화 화면으로 연결하는 것이다.

## 자료 근거와 선택

- 최종 기획서 11쪽: 최초 알림은 FCM·WebSocket, 설명은 후갱신, 재생은 후첨부, 사건 ID 기준 중복 발송 억제.
- 서정길 요구사항 6쪽 MOB-01/02/09: FCM 수신, 등급·시각·설명 갱신, 집 엣지 연결 끊김 알림. MOB-01/NFR-01의 발생→폰 수신 3초는 목표이며 실측 아님.
- 세부계획 7~8쪽: Android 우선, expo-notifications + FCM, 류지예가 FCM 수신 처리하는 분담안. 이번 사용자 지시로 개인 준비 범위에 수신 구현을 명시한다. 서버 발송 서비스 책임은 별도 확인한다.

구현 기본안은 Android의 native FCM 기기 토큰과 expo-notifications 수신 처리다. 문서의 FCM 직접 경로에 맞춰 Expo Push Service를 추가 중계로 두지 않는 방향을 우선한다. 이는 세부 기술 선택안이며 팀의 실제 발송 경로와 토큰 종류를 맞춰 확정한다.

## 전체 흐름과 책임

탐지·정책/중복 처리 → 알림 서버의 수신자 조회·발송 → FCM → Android 알림 → 사용자 선택 → 사건 ID에 해당하는 상세·시각화 화면.

앱 전경에서는 WebSocket으로 설명/재생 준비 갱신을 받는 계획이다. 앱이 열리거나 연결이 복구되면 상세 API로 현재 상태를 다시 조회한다. WebSocket을 종료 상태의 OS 푸시 대신 사용하지 않는다. 앱이 Kafka를 직접 구독하지 않는다. 설명/영상이 준비될 때까지 최초 결과 표시를 지연하지 않는다.

앱 담당: 권한/채널·기기 토큰 등록/갱신·전경 수신·알림 선택/초기 진입·사건 화면 갱신·중복/순서/오류 처리·검증 기록.

서버 연동 담당과 확인: 발송·선별/중복 정책, 기기 토큰 등록 API·가구/기기 연결, FCM 자격정보, 사건 상세 API, WebSocket 주소/메시지, 재생 API. `/internal/homes/{home_id}/recipients`는 서버 간 API이며 앱 직접 호출 대상으로 쓰지 않는다. 서버 서비스 계정 비밀키를 앱에 넣지 않는다.

## 기기 등록과 수신 초기화

1. 앱 빌드에 Firebase Android 설정을 연결하고 expo-notifications config plugin을 반영한다. Android 앱 패키지와 Firebase 등록을 일치시킨다.
2. 긴급·주의/일반 채널을 만들고 OS 알림 권한을 확인/요청한다. 거부/차단 시 명확한 설정 안내를 제공한다. 알림 권한은 회원가입·본인인증과 별개다.
3. `getDevicePushTokenAsync()`로 Android FCM 토큰을 받아 기기 등록 API에 전달한다. `getExpoPushTokenAsync()`의 Expo 토큰과 혼용하지 않는다.
4. 토큰 변경 리스너와 앱 재시작 시 등록 상태 확인으로 서버의 기기 토큰을 갱신한다. 사용자/가구/기기 연결은 팀 계정/기기 모듈의 계약을 사용한다. 로그인 UI를 새로 만들지 않되 대상 기기 연결을 생략하지 않는다.
5. 알림 수신/선택 리스너를 앱 상위에서 한 번 등록하고 화면 수명에 맞춰 정리한다.

채널은 긴급 중요도·소리·진동을 설정하되 사용자 OS 설정·권한·방해금지를 앱 채널만으로 무조건 우회한다고 보장하지 않는다. 문서의 무음에서도 울림은 별도 검증 과제다. 데이터 전송 우선순위와 화면 알림 채널 중요도는 구분한다.

## 앱 상태별 처리

| 상태 | 처리 방향 |
|---|---|
| 앱 전경 | 수신 리스너로 결과 갱신, notification handler/앱 배너 표시 정책 적용. 받은 즉시 사용자가 보던 화면을 강제로 바꾸지 않고 선택 시 사건 화면 진입 |
| 백그라운드·잠금 | 사용자에게 보이는 notification+data 형태의 메시지를 기본 검토. OS 알림 선택 시 event_id로 상세 진입 |
| 일반 종료 | 알림 선택으로 앱이 시작되면 마지막 알림 응답을 회수하고 화면 준비 후 해당 사건 진입. 초기 응답과 실시간 선택 리스너가 같은 입력을 중복 처리하지 않게 함 |
| 설정에서 강제 중지 | 일반 종료와 다름. 다시 직접 실행해야 알림이 재개되는 Android 제약을 안내·검증 |
| 오프라인·연결 복구 | 푸시 즉시 도착을 보장하지 않음. 다시 전경으로 돌아올 때 API 재조회로 누락 갱신 보완. 과거 사건 시간을 현재 시각처럼 표시하지 않음 |

사용자에게 보이는 메시지의 실제 FCM 필드·expo-notifications SDK 58 호환성은 발송 샘플로 확인한다. data-only 백그라운드 JS 실행만을 최초 긴급 알림의 표시 전제로 삼지 않는다.

## 필요한 메시지 계약

최초 알림에는 최소 사건 식별자·표시 문구·등급·발생 시각을 연결한다. 필드 이름/형식은 공식 계약 확인 전 확정하지 않는다. 영상·3D 좌표 전체는 푸시에 싣지 않고 사건 ID로 조회한다. 잠금화면 노출 문구와 민감 정보는 팀 규칙을 확인한다.

후속 메시지는 같은 사건의 설명·재생 준비 갱신을 구분할 수 있어야 한다. 메시지 ID/버전/갱신 시각 등 순서를 구분할 계약을 합의한다. 최초 알림 중복은 억제하되 같은 event_id의 정당한 후속 갱신까지 버리지 않는다. 오래된 메시지가 최신 상태를 덮지 않게 한다. 알림 입력의 임의 URL을 그대로 열지 않고 검증된 사건 화면으로만 연결한다.

## 현재 환경과 구현 순서

현재 app/package.json에 expo-notifications가 없고 Firebase 설정·수신 리스너·기기 토큰 등록·실제 푸시가 미구현이다. 기존 Expo Go/브라우저 시험은 원격 수신 검증이 아니다. Expo 공식 문서상 Android Expo Go의 원격 푸시는 지원되지 않아 개발 빌드가 필요하다.

1. 모의 알림 입력으로 사건 ID 검증·알림 선택 진입·중복/후속 갱신 로직 구현.
2. Firebase 프로젝트/Android 등록·발송 경로·기기 토큰 등록 계약을 맞추고 개발 빌드 생성.
3. Android 테스트 기기에 native FCM 토큰 등록 후 실제 한 건 수신·선택 진입 검증. 실기기를 최종 수신 검증 기준으로 둔다.
4. 전경·백그라운드·일반 종료·강제 중지·권한 거부·채널 차단·중복/지연/역순·토큰 변경·네트워크 복구 검증.
5. WebSocket 설명/재생 갱신과 현재 상태 재조회를 연결하고 전후 20초 시각화 진입 검증.

서버 접수/FCM 발송 성공을 폰 수신 성공으로 기록하지 않는다. 발생·발송·전경 수신·사용자 열람·화면 표시 시각을 구분한다. 백그라운드 OS 표시 시각을 JS 콜백 시각이나 알림 선택 시각으로 대체하지 않는다. 현재 계획 기록만 수행했으며 수신 코드 설치/빌드/실제 FCM 수신 검증은 아직 하지 않았다.

## 공식 기술 근거

확인일 2026-12-15. 아래는 수신 설계를 위한 공식 문서이며 팀 문서의 버전·라이브러리 선택을 전부 검증한 것은 아니다.

- [Expo FCM 직접 전송·native 토큰](https://docs.expo.dev/push-notifications/sending-notifications-custom/)
- [Expo 수신·알림 선택 처리](https://docs.expo.dev/push-notifications/receiving-notifications/)
- [Expo 앱 상태별 알림 동작·강제 중지](https://docs.expo.dev/push-notifications/what-you-need-to-know/)
- [Expo Notifications SDK 58: 개발 빌드·권한·토큰 변경·초기 응답](https://docs.expo.dev/versions/latest/sdk/notifications/)
- [Android 알림 채널과 사용자 제어](https://developer.android.com/develop/ui/compose/notifications/channels)
- [FCM Android 메시지 수신](https://firebase.google.com/docs/cloud-messaging/android/receive-messages)
