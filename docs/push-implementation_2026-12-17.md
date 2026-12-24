# 푸시 알림 수신 코드 구현 기록 (0W 사전 검증)

작성 2026-12-17. 근거: [FCM 푸시 연동 구축 매뉴얼](https://claude.ai/artifact/9NT4StuzRLdVcw7rW6mSht)(export: `output/manual/`), [결정 문서](planning/app-notification-decisions_2026-12-16.md) 3·3-1절, 최종 기획서 시안 3·9절.

## 한 줄 요약

앱에 "푸시를 받아 알림을 띄우고, 누르면 그 사건 화면을 여는" 코드를 넣었다. 코드 검사와 화면 확인은 끝났고, **실제 폰에서 푸시를 받는 시험은 아직** 안 했다. Firebase 파일과 실제 폰이 필요하기 때문이다.

## 바뀐 것

| 파일 | 하는 일 |
|---|---|
| `app/src/notifications/payload.ts` | 푸시 내용물 검사. 사건 번호 모양이 이상하면 버린다 |
| `app/src/notifications/pendingEvent.ts` | 알림 탭을 잠시 맡아 두었다가 화면이 준비되면 넘김. 같은 탭이 두 번 와도 한 번만 연다 |
| `app/src/notifications/channels.ts` | 알림 채널 3개(긴급·주의·일반). 긴급은 소리·진동 |
| `app/src/notifications/display.ts` | 받은 푸시를 notifee로 알림 배너로 띄움 |
| `app/src/notifications/native.ts` | 실제 푸시 처리: 권한, 토큰, 켜짐/꺼짐 상태 수신, 알림 탭 |
| `app/src/notifications/runtime.ts`, `runtime.web.ts` | Expo Go·웹에서는 실제 푸시 코드를 아예 불러오지 않게 막음(불러오면 앱이 멈춤) |
| `app/src/notifications/usePushNotifications.ts` | 화면에서 쓰는 연결 고리. 토큰을 서버에 등록하고 알림 탭을 사건 화면으로 연결 |
| `app/index.ts` | 앱이 꺼져 있을 때 받는 처리기 등록 |
| `app/app.config.js` | `app/google-services.json`이 있을 때만 Firebase 설정을 켬. 딥링크 주소 `viewops-guardian://`, 알림 권한 |
| `app/App.tsx` | 사건 화면을 기획서 순서로 정리: 요약 → 20초 다시 보기(3D/원본 전환, 준비 중·관측 불가 표시) → 의견(실제 위험·잘못된 알림·판단 어려움). 119·전화 카드는 뺌. 색은 팔레트 기준. 아래에 "개발 확인" 영역 |
| `app/src/services/api.ts` | 토큰 등록 함수 추가(모의 경로 `/devices/push-token`) |
| `tools/mock-api/server.mjs`, `server.test.mjs` | 모의 API에 토큰 등록 추가, 시험 추가 |
| `tools/push/` | 테스트 푸시 1건 보내는 스크립트(`send-test.mjs`) |
| `app/package.json` | `@react-native-firebase/app`·`messaging` 27.2.0, `react-native-notify-kit` 10.11.0, `expo-dev-client`, `expo-constants` 추가 |

## 확인한 것 (2026-12-17, 클라우드 작업 환경)

| 항목 | 결과 |
|---|---|
| 타입 검사(`tsc --noEmit`) | 통과 |
| 모의 API 시험(`node --test`) | 2개 통과(기존 + 토큰 등록) |
| 내용물 검사·중복 탭 방지 논리 | 통과(임시 시험) |
| 웹 번들 | 성공. Firebase·notifee 코드가 웹 번들에 들어가지 않음 |
| Android 번들 | 성공. 푸시 처리 코드 포함 |
| 설정 | Firebase 파일 없으면 Firebase plugin 꺼짐, 있으면 켜짐 |
| 웹 화면 | 목록 → "모의 알림 누르기" → 사건 화면 진입, 준비 중 → 자료 도착 전환 확인 |

하지 않은 것: 개발 빌드 만들기, 실제 폰 수신, 앱 꺼짐 상태 탭, 소리·진동 확인. 클라우드 환경에는 Android SDK·폰·Firebase 프로젝트가 없다.

## 내 PC에서 할 일 (순서대로)

1. 이 파일들을 `C:\workspace\mlo-02-final-team2`에 반영하고 `npm run setup`.
2. 웹 시험은 전과 같다: `npm run mock`, `npm run web` → 아래 "모의 알림 누르기".
3. 실제 푸시 시험: 매뉴얼 1단계로 Firebase 프로젝트를 만들고 `google-services.json`을 `app/`에 둔다.
4. `app` 폴더에서 `npx expo prebuild --platform android --clean` → `npx expo run:android` (Google Play가 있는 에뮬레이터 또는 실제 폰).
5. 앱 로그에 찍힌 FCM 토큰으로 `tools/push`에서 `node send-test.mjs <토큰>`.
6. 매뉴얼 9단계 체크리스트대로 켜짐·백그라운드·꺼짐 상태를 확인하고 결과를 적는다.

`.gitignore`에 서비스 계정 JSON 패턴(`*-firebase-adminsdk-*.json`, `service-account*.json`)을 추가한다. 이 기록의 모의 API 경로·푸시 필드는 공식 계약이 아니다.
