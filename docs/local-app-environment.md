# 보호자 앱 로컬 개발 환경

> 최신 범위(2026-12-14): 로그인·회원가입·본인인증 제외, 데이터 수신·시각화 중심으로 UI·디자인부터 진행한다. 아래 실행 결과는 기존 로컬 프로토타입의 기록이며 ‘다음 개발 순서’는 [최신 시각화·UI 계획](planning/2026-12-14_보호자앱_시각화_UI계획.md)으로 대체한다.

기준일: 2026-12-14. 목적은 보호자가 사건을 확인하고 의견을 남기는 흐름을, 다른 파트의 서버 완성 전에 개발하는 것이다. 담당은 5번 알림·보호자 앱이며 팀 전체 파이프라인 구현은 포함하지 않는다.

## 선택과 범위

역할표의 React Native에 맞춰 Expo와 TypeScript를 선택했다. 같은 앱 코드를 Android 에뮬레이터와 브라우저에서 빠르게 확인하고, 모의 API를 실제 API로 교체하기 쉽게 요청 코드를 분리했다. 개인 로컬 준비 선택이며 팀 합의로 기록하지 않는다.

Node HTTP 모의 API는 별도 프레임워크 설치 없이 실행한다. 스키마는 로컬 연습용이며 공식 `viewops.event.v1` 계약이 아니다. 푸시를 수신하는 대신 GET 요청으로 모의 사건 세 개를 가져온다.

## 폴더

- `app/App.tsx`: 알림 목록·사건 상세·상태 표시·피드백 화면.
- `app/src/services/api.ts`: 개발 API 주소·타입·요청·8초 제한 시간.
- `app/.env.example`: 공개 설정 예시. 기본값으로 실행하면 환경 파일 불필요.
- `tools/mock-api/server.mjs`: 로컬 사건 조회·상태 변경·피드백 접수.
- `tools/mock-api/server.test.mjs`: 요청 검증·중복·영속성 통합 시험.
- `tools/start-android.mjs`: Android 포트 연결 및 Expo 실행.
- `.local/mock-feedback.jsonl`: 모의 접수 기록. 외부 제출 대상 아님.
- `docs/evidence/local-app/`: 실제 실행 화면.

## 실행

모든 명령은 `C:\workspace\mlo-02-final-team2`에서 실행한다. Node·npm, Android 사용 시 Android Studio·SDK·JDK가 필요하다. 현재 PC의 기존 설치를 사용했다.

```powershell
cd C:\workspace\mlo-02-final-team2
# 처음 받거나 node_modules를 제외하고 옮긴 경우
npm run setup
# 터미널 1: 계속 켜 두기
npm run mock
```

터미널 2에서:

```powershell
npm run web
```

브라우저: http://localhost:8081 / API 상태: http://127.0.0.1:4100/health

Android는 Device Manager에서 `Medium_Phone_API_37.0` 에뮬레이터를 켜고 별도 터미널에서 `npm run android`를 실행한다. 스크립트가 `adb reverse tcp:4100 tcp:4100` 후 8082 포트의 Metro를 연다. 에뮬레이터 재시작 후에는 다시 실행한다. 기본 API는 양쪽 모두 `http://127.0.0.1:4100`이다. 10.0.2.2 연결은 이 PC 시험에서 실패하여 검증된 adb reverse 경로를 사용한다.

에뮬레이터가 두 대 이상 연결되면 한 대만 남겨 실행한다. API는 PC 루프백에만 바인딩하므로 휴대전화 Wi-Fi의 QR 실행만으로 연결되지는 않는다. 실기기·iOS·독립 APK는 이번에 검증하지 않았다. Expo Go 초기 개발 메뉴가 나타나면 Continue를 눌러 닫는다.

종료는 각 터미널의 Ctrl+C다. 포트가 이미 사용 중이면 기존 실행 터미널을 확인한다. `npm run check`는 별도 임시 포트와 임시 파일로 시험하며 모의 서버의 접수 기록을 바꾸지 않는다.

실행 중 ADB 장치 조회가 멈추는 현상이 한 차례 발생해 로컬 ADB 서버를 재시작하고 루트 `npm run android`의 포트 연결·Metro 실행·앱 열기를 다시 확인했다. Android 실행 스크립트에는 포트 연결 15초 제한을 두었다. 재발하면 에뮬레이터 상태와 `adb devices`를 확인하고 Android Studio의 ADB 재시작 후 다시 실행한다.

## 실제 확인 결과

| 확인 항목 | 결과 |
|---|---|
| Node / npm | 26.13.0 / 11.20.0, 기존 설치 사용 |
| JDK / Android | JDK 17.0.12, SDK android-37.0, AVD 부팅 및 Expo Go 실행 |
| 앱 구성 | Expo ~58.1.3 / React Native 0.88.2 / React 19.3.0 / TypeScript ~6.0.3 |
| TypeScript 및 API 통합 시험 | 통과. 아래 시나리오 포함 |
| Expo 의존성 호환성 | expo install --check 통과 |
| Expo Doctor | 20/20 통과 |
| 브라우저 UI | 목록→상세→모의 준비 상태 변경→오탐 선택→강제 실패→스위치 해제→재시도→서버 접수 표시 확인 |
| 관측 불가 UI | 관측 부족·재생 사용 불가를 유지하며 표시 확인 |
| Android | 네이티브 번들 성공, 포트 연결 수정 후 API 사건 목록 표시 확인. 전체 피드백 UI 시나리오는 브라우저에서만 확인 |

API 자동 시험은 사건 조회, 잘못된 대상·라벨·JSON 거부, 모의 재생 상태 변경, 최초 접수, 같은 요청의 재시도 중복 방지, 같은 ID의 다른 내용 거부, 파일 저장 및 서버 재시작 후 복원을 포함한다. 시험 파일에는 Node 테스트 1개 안에 이 시나리오들을 묶었다.

`npm audit`에서 Expo 도구의 minimatch 경로에 moderate 3건이 보고됐다. 제안된 강제 수정은 Expo SDK 하향 변경을 포함하므로 적용하지 않았다. 배포 준비 시 SDK 업데이트와 함께 재검토한다. React Native SafeAreaView 사용 중단 예정 경고가 있으며 후속 화면 정리에서 safe-area-context 적용을 검토한다.

실행 증거: [브라우저 목록](evidence/local-app/web-alert-list.png), [Android 목록](evidence/local-app/android-alert-list.png).

## 개발용 API

| 요청 | 용도 |
|---|---|
| GET /health | local-mock·공식 계약 아님 표시 |
| GET /events, /events/:id | 모의 사건 목록·상세 |
| POST /dev/prepare-demo | demo-001의 상태 문자열 변경. 영상 생성 안 함 |
| POST /feedback | eventId·label·requestId 접수 후 receivedAt 응답 |
| GET /feedback | 로컬 접수 내역 확인 |

피드백은 위험·오탐·판단 불가 중 하나다. 앱은 접수 응답 후에만 완료를 표시하고 재시도 시 같은 요청 ID를 유지한다. API는 동일 ID·동일 내용에 기존 접수를 반환하고 다른 내용은 409로 거부한다. 이 시험용 서버에는 운영용 인증·권한·다중 사용자·동시 쓰기 보장이 없다. 실제 개인정보를 넣지 않는다.

## 다음 개발 순서와 필요한 입력

1. 화면 흐름 검토: 보호대상·사건·재생 대기·관측 불가·실패 문구와 동작 확정.
2. 인증 연결: 로그인·MFA 담당이 제공하는 API와 단말 토큰·로그아웃 규칙 확인.
3. 실제 알림 연결: 이벤트 계약, 사건 ID, 푸시 페이로드, 앱 전경·배경·종료 시 진입 규칙 확인.
4. 재생 연결: 3D 좌표 포맷·샘플, 20초 영상·암호문·복호화 및 접근 권한·만료 규칙 확인.
5. 실제 피드백 연결: 접수·검토 상태, 중복 처리, 모델/정책 버전 추적 합의. 피드백을 곧바로 학습 정답으로 사용하지 않음.
6. 연락 기능과 실기기 검증: 가족 연락처·전화 확인 절차, 권한 거부·네트워크 실패·알림 중복 시험.

실제 푸시, 로그인, 보호자와 대상자 권한, 3D, 영상 재생·복호화, 전화 발신, 서버 배포, 모델 재학습은 미구현이다. 실행 코드·API 초안·시험 기록은 교육과정 요구사항·API 문서·통합 시험·개발 소스 산출물의 앱 파트 근거로 발전시킨다. 공식 제출은 하지 않았다.
