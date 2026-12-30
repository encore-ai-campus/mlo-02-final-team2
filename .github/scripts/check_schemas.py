"""schemas/ 의 JSON, YAML 파일 형식을 검사한다.

- "$schema" 가 있으면 JSON Schema 규격에 맞는지 본다.
- "openapi" 가 있으면 OpenAPI 규격에 맞는지 본다.
- 둘 다 없으면 파일이 읽히는지만 본다.
"""

import json
import sys
from pathlib import Path

import yaml
from jsonschema.validators import validator_for
from openapi_spec_validator import validate as validate_openapi

ROOT = Path(__file__).resolve().parents[2]


def check(path: Path) -> str:
    """검사한 종류를 돌려준다. 문제가 있으면 예외가 난다."""
    text = path.read_text(encoding="utf-8")
    data = json.loads(text) if path.suffix == ".json" else yaml.safe_load(text)
    if isinstance(data, dict) and "openapi" in data:
        validate_openapi(data, base_uri=path.resolve().as_uri())
        return "OpenAPI"
    if isinstance(data, dict) and "$schema" in data:
        validator = validator_for(data, default=None)
        if validator is None:
            raise ValueError(f"모르는 $schema: {data['$schema']}")
        validator.check_schema(data)
        return "JSON Schema"
    return "읽기만 확인"


def main(folder: Path) -> int:
    files = sorted(p for p in folder.rglob("*") if p.suffix in {".json", ".yaml", ".yml"})
    failed = 0
    for path in files:
        name = path.relative_to(folder.parent).as_posix()
        try:
            print(f"[통과] {name}: {check(path)}")
        except Exception as error:  # 하나가 틀려도 나머지 결과를 보여 준다.
            failed += 1
            reason = getattr(error, "message", None) or str(error)
            print(f"[실패] {name}: {reason.splitlines()[0]}")
    print(f"스키마 파일 {len(files)}개, 실패 {failed}개")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(ROOT / "schemas"))
