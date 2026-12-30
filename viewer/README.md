# viewer: 공통 뷰어 코어·PC 모니터링

[← 전체 README](../README.md)

사건 20초를 3D로 재생하는 공통 코어와 Windows PC 프로그램이다. 코어는 폰 앱에서도 쓴다.

- **파트:** 6
- **실행 환경:** TypeScript · Windows .exe, 폰 WebView

## 아키텍처

![파트 6 리얼리티뷰·PC 모니터링 상세 아키텍처. 아래쪽 PC 모니터링 프로그램이 이 폴더다](../docs/images/architecture/09-part6-reality.png)

파트 6 리얼리티뷰·PC 모니터링 상세 아키텍처. 아래쪽 PC 모니터링 프로그램이 이 폴더다

![기획서 시안: 같은 시점의 3D 모델링 뷰와 리얼리티뷰](../docs/images/concept/pc-viewer.jpg)

기획서 시안: 같은 시점의 3D 모델링 뷰와 리얼리티뷰

## 지키는 기준

- 리얼리티뷰, 3D 모델링 뷰, 원본은 같은 시각과 같은 시점을 공유하며 전환한다.
- 자산이 없거나 렌더에 실패하면 3D 모델링 뷰를 보여준다.
- 보지 못한 구간은 자세를 지어내지 않고 "추정 불가"로 표시한다. 불과 연기는 붉은 마커로만 표시한다.
- PC에서 원본은 메모리에서만 복호화하고, 개인키는 Windows 보호 저장소에 둔다.
- 공통 뷰어 코어는 보호자 폰 앱도 같은 코드를 쓴다.

## 기술 스택

| 구분 | 사용 기술 | 쓰는 곳 |
|---|---|---|
| 언어 | TypeScript 7.1, Python 3.12 | viewer/ · reality/ |
| PC 프로그램 | Electron 45, electron-builder 26, electron-updater | Windows .exe 설치본과 업데이트 |
| 화면 | React 19, Vite 8 | 사건 목록, 타임라인, 보기 전환 |
| 3D 렌더링 | three.js 0.188, Spark.js 2.4(가우시안 렌더러) | 리얼리티뷰와 3D 모델링 뷰 |
| 관절 구동 | Spark.js SplatSkinning | 17관절로 아바타 움직이기 |
| 복호화·키 | hpke-js 1.8, AES-256-GCM, safeStorage | 원본은 메모리에서만 재생 |

## 폴더 구조

| 폴더 | 내용 |
|---|---|
| `core/` | 장면, 시점, 20초 타임라인, 관절 보간 |
| `skeleton/` | 3D 모델링 뷰 |
| `reality/` | 가우시안 장면, 관절 구동 |
| `desktop/main/` | 로그인, 키, 다운로드, 업데이트 |
| `desktop/renderer/` | React 화면. 부르는 방향은 app → pages → features → common |
| `desktop/shared/` | 화면과 메인이 함께 지키는 약속 |
| `desktop/fake/` | 서버를 흉내 내는 더미. 시험판에만 들어간다 |
| `mobile/` | 폰 WebView용 묶음 |

`reality/`에는 학습한 방을 확인하는 시험용 웹 뷰어가 있다. `reality/start_viewer.bat`을 실행하면 열리고, 장면 파일은 저장소에 없는 `3dgs/results`에서 읽는다.

| 방 안에서 둘러보기 (첫 학습) | 위에서 내려다보는 어라운드 뷰 |
|---|---|
| ![시험용 뷰어의 시작 시점](../docs/evidence/restroom-3dgs/06-viewer/viewer-start.jpg) | ![방 상자로 자른 어라운드 뷰](../docs/evidence/restroom-3dgs/06-viewer/around-box-crop-90.jpg) |

학습 과정과 화질 점수는 [reality/의 시험 결과](../reality/README.md#시험-결과)에 있다.

## PC 프로그램 실행

`desktop/`에서 Node.js 24로 실행한다. 지금은 서버 없이 더미로 도는 시험판만 쓸 수 있다.

| 명령 | 하는 일 |
|---|---|
| `npm ci` | 패키지 설치 |
| `npm run dev` | 고치면서 보기 |
| `npm run typecheck` · `npm run layers` · `npm test` | 타입, 폴더끼리 부르는 방향, 단위 시험 |
| `npm run build:fake` 다음 `npm run e2e` | 프로그램을 켜서 직접 눌러 보는 시험 |
| `npm run dist:fake` | 시험판 설치 파일 만들기. `release/trial/`에 생긴다 |

- 시험판 위쪽의 **시험판** 단추로 새 사건, 연결 끊김, 차단 같은 상황을 만들 수 있다.
- 원본 영상 화면은 `fake/assets/original.mp4`가 있어야 재생된다. 영상은 저장소에 올리지 않는다.
- 진짜 서버가 생기면 `desktop/main/services/server.ts`만 채운다. 화면은 고치지 않는다.
- 리얼리티뷰는 아직 붙이지 않아 3D 모델링 뷰로 바꿔 보여준다.

## 다른 파트와 주고받는 것

| 방향 | 내용 | 상대·형식 |
|---|---|---|
| 받음 | 20초 좌표, 암호문, 감싼 키 | GET /replay |
| 받음 | 로그인, 열람 권한 | Keycloak, 계정 서버 |
| 나감 | 방 구역 | 계정 서버 |
| 나감 | 피드백 | feedback.v1 |
| 제공 | 공통 뷰어 코어 | 파트 5 앱 |

**관련 README:** [reality/](../reality/README.md) · [services/replay/](../services/replay/README.md) · [account/](../account/README.md) · [app/](../app/README.md) · [schemas/](../schemas/README.md)

---

이전: [app/](../app/README.md) · 다음: [reality/](../reality/README.md)
