"""개발 환경용 .env 를 만든다. 이미 있으면 건드리지 않는다."""

import base64
import secrets
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXAMPLE = HERE / ".env.example"
TARGET = HERE / ".env"


def make_value(name: str) -> str:
    if name == "AIRFLOW_FERNET_KEY":
        # Fernet 키는 32바이트를 URL-safe base64 로 적은 값이어야 한다.
        return base64.urlsafe_b64encode(secrets.token_bytes(32)).decode()
    # DB 비밀번호가 접속 주소에 들어가므로 URL 에 안전한 글자만 쓴다.
    return secrets.token_urlsafe(32)


def main() -> int:
    if TARGET.exists():
        print(f"이미 있어서 그대로 둡니다: {TARGET}")
        return 0

    lines = []
    for line in EXAMPLE.read_text(encoding="utf-8").splitlines():
        name, sep, value = line.partition("=")
        if sep and not line.startswith("#") and not value:
            line = f"{name}={make_value(name)}"
        lines.append(line)

    TARGET.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"만들었습니다: {TARGET}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
