# services: 서버 프로그램 모음

[← 전체 README](../README.md)

Python FastAPI로 만드는 서버들이다. 계정·기기 서버만 Java라서 account/에 따로 둔다.

- **담당:** 서비스별 담당
- **기술:** Python 3.12, FastAPI, Pydantic

## 서비스

| 서비스 | 하는 일 | 담당 |
|---|---|---|
| [ingest/](ingest/README.md) | 엣지 메시지를 mTLS로 받아 바로 Kafka에 넣는다. 업로드 주소도 발급한다. | 파트 4 · 이어진 |
| [decision/](decision/README.md) | event.v1을 받아 ml/graph의 판정 그래프를 실행하고, 등급과 설명 갱신을 알림 서비스로 넘긴다. | 담당 확정 필요 |
| [serving/](serving/README.md) | 등록된 모델을 API로 제공한다. | 파트 4 · 이어진 |
| [notify/](notify/README.md) | 알림 선별, 중복 억제, 수신자 조회, FCM 발송을 맡는다. | 담당 확정 필요 |
| [replay/](replay/README.md) | 사건 20초 좌표와 암호문 내려받기 주소를 주고, 암호문 보관·삭제를 맡는다. 열람 권한은 계정 서버에 확인한다. | 담당 확정 필요 |

## 공통 기준

- 서버 안에 로그인·접속 상태를 두지 않는다. 갱신은 Redis로 전달해 어느 서버에 붙어도 받는다.
- 모든 요청과 데이터에 `tenant_id`(기관)를 넣고, 다른 기관 요청은 403으로 막는다.
- 메시지와 API 형식은 [schemas/](../schemas/README.md)에 등록한 것만 쓴다.
- 영상은 API를 거치지 않는다. 권한을 확인한 뒤 5분 만료 주소만 준다.

**관련 README:** [account/](../account/README.md) · [infra/](../infra/README.md) · [ml/](../ml/README.md) · [app/](../app/README.md) · [viewer/](../viewer/README.md)

---

이전: [infra/](../infra/README.md) · 다음: [account/](../account/README.md)
