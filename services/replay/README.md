# services/replay: 재생 서비스

[← 전체 README](../../README.md) · [서버 프로그램 모음](../README.md)

사건 20초 좌표와 암호문 내려받기 주소를 주고, 암호문 보관·삭제를 맡는다. 열람 권한은 계정 서버에 확인한다.

- **담당:** 담당 확정 필요
- **기술:** FastAPI

## 아키텍처

![오른쪽 아래 재생 서비스가 이 서비스다](../../docs/images/architecture/10-part7-account.png)

오른쪽 아래 재생 서비스가 이 서비스다

## 지키는 기준

- 암호문과 감싼 키만 보관한다. 서버는 원본을 열 수 없다.
- 열람 권한을 계정 서버에 확인한 뒤 5분 만료 주소를 준다.
- 암호문은 30일 뒤 삭제한다.

## 다른 파트와 주고받는 것

| 방향 | 내용 | 상대·형식 |
|---|---|---|
| 받음 | 20초 암호문 + 감싼 키 | 엣지 |
| 받음 | 20초 관절 좌표 | state.v1 |
| 받음 | 열람 허용 여부 | 계정 서버 `POST /internal/authz/check` |
| 나감 | 좌표, 내 기기 몫의 키, 암호문 주소 | `GET /replay/{event_id}` |

**관련 README:** [app/](../../app/README.md) · [viewer/](../../viewer/README.md) · [account/](../../account/README.md) · [edge/](../../edge/README.md) · [schemas/](../../schemas/README.md)
