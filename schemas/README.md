# schemas: 연결 규격

[← 전체 README](../README.md)

파트끼리 주고받는 형식은 여기에 등록한 것만 쓴다. 파티션 키는 home_id, 시각은 UTC 밀리초이고, 이름·전화·주소는 넣지 않는다.

- **담당:** 전 파트 공통
- **기술:** 메시지 스키마, OpenAPI

## 폴더 구조

| 폴더 | 내용 |
|---|---|
| `messages/` | Kafka 메시지 6개: state, event, feedback, log, device, registry (모두 v1) |
| `dictionary/` | 표준 사전: 관절 17점, 단위, 코드 |
| `api/` | 서비스 사이 API 계약 |
| `crypto/` | 엣지·폰·PC가 같은 값으로 검사하는 암호화 시험 값 |

## Kafka 토픽

| 토픽 | 보내는 쪽 | 담는 내용 | 주기 | 받는 쪽 |
|---|---|---|---|---|
| viewops.state.v1 | 엣지 | 17관절 3D 좌표(m), 신뢰도, 관측 카메라 수, observable, 보정 버전 | 사건 구간 20초, 10Hz | bronze, 재생 서비스 |
| viewops.event.v1 | 엣지 | event_id, WHERE·HOW·WHAT·WHY, RISK, 점수, 지속 시간, 모델·정책 버전, 화재 결과 | 사건 확정 시 | 판정 그래프, 알림 서비스, bronze |
| viewops.feedback.v1 | 폰 앱, PC | event_id, FB_ 코드, 메모, 미탐 신고 시각 | 보호자가 누를 때 | bronze → silver.labels |
| viewops.log.v1 | 전체 서비스 | event_id, 서비스 이름, 단계, 지연, 오류 | 상시 | Loki, bronze.logs_raw |
| viewops.device.v1 | 엣지 | 하트비트, 모델 칸·보정 버전, 배포 결과, 재보정 신호 | 1분 | 배포, 앱 연결 끊김 알림, bronze |
| viewops.registry.v1 | 계정 서버 | 기관·가구·엣지 등록 변경, 수신자 목록·방 구역 버전 | 바뀔 때 | bronze, 엣지 갱신 |

## 서비스 사이 API

| 부르는 쪽 → 받는 쪽 | API | 용도 |
|---|---|---|
| 엣지 → 수집 API | POST 메시지 · 업로드 주소 요청 (mTLS) | 사건, 3D 상태, 하트비트, 로그 |
| 폰·PC → 재생 서비스 | GET /replay/{event_id} | 20초 좌표, 내 기기 몫의 키, 암호문 내려받기 주소 |
| 알림 → 계정 서버 | GET /internal/homes/{home_id}/recipients | 등급별 수신 기기 |
| 재생 → 계정 서버 | POST /internal/authz/check | 원본·리얼리티뷰 열람 권한 |
| 인증서 발급 → 계정 서버 | POST /internal/edge/{id}/activated | 발급 완료, 인증서 지문 |
| 엣지 → 계정 서버 | GET /edge/v1/recipient-list<br>GET /edge/v1/room-zones | 서명된 수신자 목록, 방 구역 |

## 파일로 주고받는 것

| 이름 | 만드는 쪽 → 쓰는 쪽 | 내용 |
|---|---|---|
| 모델 패키지 | 파트 4 → 1 | manifest.json, manifest.sig, LoRA 또는 ONNX, 정책 파일, 호환 보정 버전 |
| 판정 정책 | 파트 2 → 1, 2 | 지속 시간·점수 기준·등급 (YAML, 버전 포함) |
| 암호화 클립 | 파트 1 → 저장소 → 폰·PC | 20초 암호문 1개 + 기기 수만큼 감싼 키 |
| 3D 자산 | 파트 6 → PC | 방·아바타 가우시안, 뼈 가중치, 버전·해시, 가구별 암호화 |
| 표준 사전 | 파트 3 → 전 파트 | 관절 17점, 단위, ACT·EVT·FB·SEV·LBL·VLM 코드 |

## VLM 출력 칸별 허용 값

| 칸 | 뜻 | 값 |
|---|---|---|
| WHERE | 어디서 | LIVING, BEDROOM, KITCHEN, BATHROOM, HALL, UNK |
| HOW | 어떻게 | WALK, FALL, FALLEN, SIT, LIE, STAND_UP, STAND, OTHER |
| WHAT | 무엇 위에 | BED, SOFA, CHAIR, TOILET, FLOOR, NONE, UNK |
| WHY | 왜 | NONE, SLIP, LOSE_BALANCE, FAINT, UNK |

## 여러 기관을 받기 위한 기준

| 항목 | 기준 |
|---|---|
| 기관 분리 | 기관 아래에 가구를 둔다. DB 행, Kafka 메시지, 저장소 경로, Redis 키에 모두 tenant_id를 넣고, 다른 기관 요청은 403으로 막는다. 일반 가정은 기본 기관 하나에 속한다. |
| 서버 늘리기 | 서버 안에 로그인·접속 상태를 두지 않는다. WebSocket 갱신은 Redis로 전달해 어느 서버에 붙어도 받는다. |
| 영상 전송 | API는 권한만 확인하고 5분 만료 주소를 준다. 암호문은 엣지·폰·PC가 저장소와 직접 주고받는다. |
| 몰림 대비 | 수집 API는 받자마자 Kafka에 넣고 끝낸다. 사용자·기기·기관별 요청 횟수를 제한한다. |

**관련 README:** [edge/](../edge/README.md) · [ml/](../ml/README.md) · [data/](../data/README.md) · [infra/](../infra/README.md) · [services/](../services/README.md) · [account/](../account/README.md) · [app/](../app/README.md) · [viewer/](../viewer/README.md)

---

이전: [reality/](../reality/README.md) · 다음: [prompts/](../prompts/README.md)
