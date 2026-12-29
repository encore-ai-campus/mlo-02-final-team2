# schemas: 연결 규격

파트끼리 주고받는 형식은 여기에 등록한 것만 쓴다. 파티션 키는 home_id, 시각은 UTC 밀리초이고, 이름·전화·주소는 넣지 않는다.

- 담당: 전 파트 공통
- 기술: 메시지 스키마, OpenAPI

## 폴더

| 폴더 | 내용 |
|---|---|
| `messages/` | Kafka 메시지 6개: state, event, feedback, log, device, registry (모두 v1) |
| `dictionary/` | 표준 사전: 관절 17점, 단위, 코드 |
| `api/` | 서비스 사이 API 계약 |
| `crypto/` | 엣지·폰·PC가 같은 값으로 검사하는 암호화 시험 값 |
