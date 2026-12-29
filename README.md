# 뷰엉이

집 안 엣지에서 위험을 판정하고, 보호자가 3D와 원본 20초로 확인하고, 확인 결과가 다시 학습으로 돌아가는 서비스입니다.

지금은 초기 폴더 구조만 있고 실행 코드는 없습니다. 기준 문서는 「뷰엉이 파트별 상세 아키텍처」(2026-12-23)입니다.

## 폴더 구조

| 폴더 | 내용 | 담당 |
|---|---|---|
| [`edge/`](edge/README.md) | 엣지 비전 | 파트 1 · 유성원 |
| [`ml/`](ml/README.md) | 위험 모델·자동 학습 | 파트 2 · 홍석환 |
| [`data/`](data/README.md) | 데이터 표준화·데이터셋 | 파트 3 · 박준범 |
| [`infra/`](infra/README.md) | 메시징·데이터 레이크·인프라 | 파트 4 · 이어진 |
| [`services/`](services/README.md) | 서버 프로그램 모음 | 서비스별 담당 |
| [`account/`](account/README.md) | 계정·기기 관리 서버 | 파트 7 · 서정길 |
| [`app/`](app/README.md) | 보호자 모바일 앱 | 파트 5 · 류지예 |
| [`viewer/`](viewer/README.md) | 공통 뷰어 코어·PC 모니터링 | 파트 6 · 서정길 |
| [`reality/`](reality/README.md) | 방 3DGS·아바타 제작 | 파트 6 · 서정길 |
| [`schemas/`](schemas/README.md) | 연결 규격 | 전 파트 공통 |
| [`prompts/`](prompts/README.md) | 파트별 프롬프트 기록 | 전 파트 공통 |
| [`tests/`](tests/README.md) | 통합·보안 테스트 | 전 파트 공통 |
| [`docs/`](docs/README.md) | 문서 | 전 파트 공통 |
| `.github/workflows/` | 검사, 이미지 빌드, 모델 패키지 서명 | 파트 4 · 이어진 |

## 언어

- 서버: Python(FastAPI). 계정·기기 서버만 Java(Spring Boot)
- 보호자 앱: TypeScript(Expo)
- PC 프로그램: TypeScript(Electron)

## 올리지 않는 것

- 영상, 데이터셋, 모델 가중치, 3D 자산, Unreal 프로젝트
- 비밀번호, 토큰, 인증서와 키, `.env`

빈 폴더는 `.gitkeep`으로 유지합니다. 첫 파일을 넣을 때 지우면 됩니다.
