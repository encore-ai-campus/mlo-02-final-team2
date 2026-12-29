# edge: 엣지 비전

집 안 엣지 PC에서 카메라 3대를 받아 위험을 판정하고, 사건 구간만 암호화해 보낸다.

- 담당: 파트 1 · 유성원
- 기술: Python 3.12, PyTorch, Transformers, ONNX Runtime GPU, OpenCV, FFmpeg

## 폴더

| 폴더 | 내용 |
|---|---|
| `config/` | 기기 설정(edge.yaml) |
| `config/policy/` | 판정 정책 파일(읽기 전용, 원본은 ml/policy) |
| `capture/` | 카메라 3대 수신, 묶기, 링 버퍼 |
| `calib/` | 내부값·외부값, 방 좌표 |
| `vlm/` | 창 구성, 추론, 한 줄 해석 |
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
