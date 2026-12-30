# AI 작업 규칙

AI 도구로 이 저장소에서 작업할 때 지키는 공통 규칙이다. README와 뷰옵스에 있는 규칙을 모았다. 내용이 다르면 README를 따르고 이 파일을 고친다.

## 시작하기 전에

- [README.md](README.md)와 작업할 폴더의 README를 먼저 읽는다. 지키는 기준, 폴더 구조, 다른 파트와 주고받는 것이 있다.
- 뷰옵스를 연결했으면 `hub_start`로 내 작업과 알림을 확인한다.

## 올리지 않는 것

이 저장소는 누구나 볼 수 있다.

- 비밀번호, 토큰, 인증서와 키, `.env`
- 영상, 데이터셋, 모델 가중치, 3D 자산, Unreal 프로젝트
- 이름, 전화번호, 주소 같은 개인정보. 프롬프트 기록([prompts/](prompts/README.md))에도 적지 않는다.

## 파트 사이의 형식

- 파트끼리는 [schemas/](schemas/README.md)에 등록한 형식만 주고받는다.
- 모든 메시지에 `home_id`와 `tenant_id`를 싣고, 시각은 UTC 밀리초로 적는다.
- 뷰옵스에 등록된 계약은 직접 고치지 않고 `hub_contract_propose`로 제안한다.

## 코드와 테스트

- Python은 3.12를 쓴다. 다른 언어와 버전은 README의 기술 스펙을 따른다.
- 들여쓰기와 줄바꿈은 [.editorconfig](.editorconfig)를 따른다.
- 한 파트의 테스트는 그 파트 폴더에, 여러 파트를 걸친 테스트는 [tests/](tests/README.md)에 둔다.
- 빈 폴더에 첫 파일을 넣으면 `.gitkeep`을 지운다.

## 커밋과 PR

- 커밋 메시지는 역할 키로 시작한다. 예: `[part4] 코드추가 - 수집 API 뼈대`
- WBS 번호가 있는 작업은 PR 제목이나 커밋에 번호를 적는다. 예: `4.1.2 저장소 뼈대`
- 실행하거나 확인하지 않은 것은 했다고 쓰지 않고 "실행 안 함"이라고 적는다.

## PR에서 도는 검사

[.github/workflows/checks.yml](.github/workflows/checks.yml)이 PR마다 세 가지를 검사한다. 올리기 전에 같은 검사를 PC에서 돌려 볼 수 있다.

| 검사 | 하는 일 | PC에서 실행 |
|---|---|---|
| 테스트 | Python 문법을 보고 `test_*.py`를 실행한다 | `python .github/scripts/run_tests.py` |
| 스키마 | `schemas/`의 JSON Schema와 OpenAPI 형식을 본다 | `python .github/scripts/check_schemas.py` |
| 비밀값 | PR의 커밋 기록에서 비밀값을 찾는다 | PR에서만 실행 |

- 테스트에 필요한 패키지는 테스트 파일과 같은 폴더나 그 위 폴더의 `requirements.txt`에 적는다. 가장 가까운 파일을 쓴다.
- 스키마 검사는 먼저 `pip install -r .github/scripts/requirements.txt`가 필요하다.
- 비밀값이 걸리면 파일에서 지워도 기록에 남는다. 그 값을 폐기하고 새로 발급한다.
