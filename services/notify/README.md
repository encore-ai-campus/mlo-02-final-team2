# services/notify: 알림 서비스

[← 전체 README](../../README.md) · [서버 프로그램 모음](../README.md)

알림 선별, 중복 억제, 수신자 조회, FCM 발송을 맡는다.

- **담당:** 담당 확정 필요
- **기술:** FastAPI, FCM 서버 SDK

## 아키텍처

![왼쪽 위 알림 서비스가 이 서비스다](../../docs/images/architecture/08-part5-app.png)

왼쪽 위 알림 서비스가 이 서비스다

## 지키는 기준

- 긴급 알림을 먼저 보내고, 설명과 재생 자료는 기다리지 않는다.
- `event_id`로 중복 발송을 막는다.

## 다른 파트와 주고받는 것

| 방향 | 내용 | 상대·형식 |
|---|---|---|
| 받음 | event.v1 | Kafka |
| 받음 | 등급, 설명 갱신 | 판정 그래프 |
| 받음 | 등급별 수신 기기 | 계정 서버 `GET /internal/homes/{home_id}/recipients` |
| 나감 | 최초 알림, 갱신 | FCM, WebSocket |

**관련 README:** [app/](../../app/README.md) · [account/](../../account/README.md) · [services/decision/](../../services/decision/README.md) · [schemas/](../../schemas/README.md)
