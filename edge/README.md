# edge: 엣지 비전

[← 전체 README](../README.md)

집 안 엣지 PC에서 카메라 3대를 받아 위험을 판정하고, 사건 구간만 암호화해 보낸다.

- **파트:** 1
- **실행 환경:** Python 3.12 · Windows · RTX 5080 16GB

## 아키텍처

![파트 1 엣지 비전 상세 아키텍처. M1~M10은 엣지 모듈 번호](../docs/images/architecture/02-part1-edge.png)

파트 1 엣지 비전 상세 아키텍처. M1~M10은 엣지 모듈 번호

> 그림은 최초 학습 전 설계다. VLM의 입력과 출력은 2026-12-30 최초 학습 보고서에 맞춘 아래 내용을 따른다.

## 지키는 기준

- 평소 영상은 메모리에만 두고 12초가 지나면 사라진다. 디스크에 쓰지 않는다.
- 사건이 확정되면 앞 10초와 뒤 10초를 묶어 암호화한 20초 클립만 밖으로 나간다.
- VLM은 카메라마다 2.5초 창(5fps, 13장)을 따로 판정해 행동 10종의 확률을 낸다. 3대 중 한 대라도 위험이면 위험으로 본다.
- 보이지 않는 구간은 정상으로 보지 않는다. 관측 카메라가 2대 미만이면 3D를 "추정 불가"(`observable=false`)로 남기고, 3대 모두 안 보이면 "관측 불가"로 남긴다.
- 서버와 연결이 끊겨도 집 안 경보는 울린다. 보내지 못한 메시지는 대기열에 쌓았다가 복구 후 보낸다.
- 모델은 현재 칸과 신규 칸 두 개로 두고, 서명 확인이나 카나리에 실패하면 현재 칸을 유지한다.

## 기술 스택

| 구분 | 사용 기술 | 쓰는 곳 |
|---|---|---|
| 언어 | Python 3.12 | 엣지 전체 |
| 카메라·보정 | OpenCV 4.x, ChArUco, aniposelib 0.8 | capture, calib |
| 위험 판정 | PyTorch, Transformers 5.27, PEFT 0.22<br>Gemma 4 E2B-it bf16 + LoRA | vlm: 카메라별 2.5초 창마다 행동 확률 출력 |
| 화재·연기 | Ultralytics 8.4 → ONNX Runtime GPU 1.32 | fire: 학습 후 ONNX로 실행 |
| 자세 추정 | YOLO pose 또는 RTMPose(rtmlib) | pose: 사건 구간 2D 17관절 |
| 3D 계산 | NumPy, 가중 DLT 삼각측량, One Euro 필터 | pose: 3D 관절과 떨림 제거 |
| 판정 | 표준 라이브러리, PyYAML, Pydantic | decide: 상태 기계, 정책 파일 |
| 영상·암호화 | FFmpeg H.264, cryptography(AES-256-GCM, Ed25519), HPKE 라이브러리(pyhpke 후보) | clip: 20초 클립과 키 감싸기 |
| 전송 | httpx(mTLS), SQLite WAL | transport: 대기열과 재전송 |
| 시험 | pytest, fake 모드(카메라 없이 실행) | tests, fake |

## 폴더 구조

| 폴더 | 내용 |
|---|---|
| `config/` | 기기 설정(edge.yaml) |
| `config/policy/` | 판정 정책 파일(읽기 전용, 원본은 ml/policy) |
| `capture/` | 카메라 3대 수신, 묶기, 링 버퍼 |
| `calib/` | 내부값·외부값, 방 좌표 |
| `vlm/` | 창 구성, 추론, 위험 확률 계산 |
| `fire/` | 화재 검출과 연속 규칙 |
| `pose/` | 2D 추정, 삼각측량, 품질 |
| `decide/` | 상태 기계, event.v1 생성 |
| `alarm/` | 집 안 경보 |
| `clip/` | 20초 인코딩, 암호화 |
| `transport/` | 대기열, mTLS 전송, 하트비트 |
| `slots/` | 모델 두 칸, 서명 확인, 카나리 |
| `drift/` | 재투영 오차, 재보정 신호 |
| `fake/` | 카메라 없이 실행하는 가짜 입력 |
| `tests/` | 단위 테스트 |

## 다른 파트와 주고받는 것

| 방향 | 내용 | 상대·형식 |
|---|---|---|
| 나감 | event, state, device, log | 수집 API |
| 나감 | 20초 암호문 + 감싼 키 | 재생 서비스 |
| 받음 | 서명된 모델 패키지 | 파트 4 |
| 받음 | 수신자 목록, 방 구역 | 계정 서버 |
| 받음 | 설명 요청(event_id) | 판정 그래프 |

**관련 README:** [services/ingest/](../services/ingest/README.md) · [ml/](../ml/README.md) · [infra/](../infra/README.md) · [account/](../account/README.md) · [schemas/](../schemas/README.md)

---

다음: [ml/](../ml/README.md)
