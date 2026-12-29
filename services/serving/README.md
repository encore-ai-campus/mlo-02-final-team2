# services/serving: 모델 서빙 API

[← 전체 README](../../README.md) · [서버 프로그램 모음](../README.md)

등록된 모델을 API로 제공한다.

- **담당:** 파트 4 · 이어진
- **기술:** FastAPI, Uvicorn, Pydantic

## 아키텍처

![실시간 서비스 영역의 모델 서빙이 이 서비스다](../../docs/images/architecture/01-overall.png)

실시간 서비스 영역의 모델 서빙이 이 서비스다

## 지키는 기준

- MLflow에 등록된 모델만 제공한다.

## 다른 파트와 주고받는 것

| 방향 | 내용 | 상대·형식 |
|---|---|---|
| 받음 | 등록 모델 | MLflow Registry |

**관련 README:** [ml/](../../ml/README.md) · [infra/](../../infra/README.md)
