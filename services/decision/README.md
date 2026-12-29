# services/decision: 판정 그래프 실행 서비스

[← 전체 README](../../README.md) · [서버 프로그램 모음](../README.md)

event.v1을 받아 ml/graph의 판정 그래프를 실행하고, 등급과 설명 갱신을 알림 서비스로 넘긴다.

- **담당:** 담당 확정 필요
- **기술:** FastAPI, LangGraph

## 아키텍처

![오른쪽 위 LangGraph 판정 그래프가 이 서비스다](../../docs/images/architecture/03-part2-realtime.png)

오른쪽 위 LangGraph 판정 그래프가 이 서비스다

## 지키는 기준

- 상태 누적, 맥락 조회, 재확인, 설명 생성, 알림 순서로 처리한다.
- 그래프 코드는 `ml/graph`에 두고 이 서비스는 실행만 맡는다.

## 다른 파트와 주고받는 것

| 방향 | 내용 | 상대·형식 |
|---|---|---|
| 받음 | event.v1 | Kafka |
| 받음 | case_index | Delta gold |
| 나감 | 설명 요청(event_id) | 엣지 |
| 나감 | 등급, 설명 갱신 | 알림 서비스 |

**관련 README:** [ml/](../../ml/README.md) · [edge/](../../edge/README.md) · [services/notify/](../../services/notify/README.md) · [schemas/](../../schemas/README.md)
