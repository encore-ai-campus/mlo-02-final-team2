# services/ingest: 이벤트 수집 API

[← 전체 README](../../README.md) · [서버 프로그램 모음](../README.md)

엣지 메시지를 mTLS로 받아 바로 Kafka에 넣는다. 업로드 주소도 발급한다.

- **담당:** 파트 4 · 이어진
- **기술:** FastAPI, Uvicorn, Pydantic, confluent-kafka

## 아키텍처

![왼쪽 위 이벤트 수집 API가 이 서비스다](../../docs/images/architecture/07-part4-infra.png)

왼쪽 위 이벤트 수집 API가 이 서비스다

## 지키는 기준

- 인증서, 서명, 시각, 중복, 스키마를 확인하고 받자마자 Kafka에 넣는다.
- 사용자·기기·기관별로 요청 횟수를 제한한다.

## 다른 파트와 주고받는 것

| 방향 | 내용 | 상대·형식 |
|---|---|---|
| 받음 | event, state, device, log | 엣지, mTLS |
| 받음 | feedback | 폰 앱, PC 프로그램 |
| 나감 | viewops.*.v1 메시지 | Kafka |

**관련 README:** [edge/](../../edge/README.md) · [infra/](../../infra/README.md) · [schemas/](../../schemas/README.md)
