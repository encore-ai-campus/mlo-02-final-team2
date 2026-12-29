# services: 서버 프로그램 모음

Python FastAPI로 만드는 서버들이다. 계정·기기 서버만 Java라서 account/에 따로 둔다.

- 담당: 서비스별 담당
- 기술: Python 3.12, FastAPI, Pydantic

## 폴더

| 폴더 | 내용 |
|---|---|
| `ingest/` | 이벤트 수집 API |
| `decision/` | 판정 그래프 실행 서비스 |
| `serving/` | 모델 서빙 API |
| `notify/` | 알림 서비스 |
| `replay/` | 재생 서비스, 암호문 보관·삭제 |
