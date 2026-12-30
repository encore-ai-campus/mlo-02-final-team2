"""저장소의 Python 문법을 확인하고, 테스트를 파트별로 나눠 실행한다.

파트마다 필요한 패키지가 다르므로 가상 환경을 따로 만든다.
필요한 패키지는 테스트 파일에서 가장 가까운 requirements.txt 에서 읽는다.
"""

import ast
import os
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PYTEST = "pytest==9.2.0"


def python_files() -> list[Path]:
    """Git 에 올라간(올릴) Python 파일만 본다."""
    listed = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", "*.py"],
        cwd=ROOT, capture_output=True, check=True,
    ).stdout.decode("utf-8")
    return sorted(ROOT / name for name in listed.split("\0") if name and (ROOT / name).is_file())


def syntax_errors(files: list[Path]) -> list[str]:
    errors = []
    for path in files:
        try:
            ast.parse(path.read_bytes(), filename=str(path))
        except (SyntaxError, ValueError) as error:
            errors.append(f"{path.relative_to(ROOT).as_posix()}: {error}")
    return errors


def unit_of(test: Path) -> Path:
    """테스트를 함께 돌릴 폴더. requirements.txt 가 있는 가장 가까운 폴더이고, 없으면 맨 위 폴더다."""
    for folder in test.parents:
        if folder == ROOT:
            break
        if (folder / "requirements.txt").is_file():
            return folder
    return ROOT / test.relative_to(ROOT).parts[0] if test.parent != ROOT else ROOT


def run_unit(unit: Path, tests: list[Path]) -> bool:
    with tempfile.TemporaryDirectory() as temp:
        subprocess.run([sys.executable, "-m", "venv", temp], check=True)
        python = str(Path(temp) / ("Scripts/python.exe" if os.name == "nt" else "bin/python"))
        packages = [PYTEST]
        if (unit / "requirements.txt").is_file():
            packages += ["-r", str(unit / "requirements.txt")]
        install = [python, "-m", "pip", "install", "--quiet", "--disable-pip-version-check", *packages]
        if subprocess.run(install).returncode != 0:
            return False
        names = [str(test.relative_to(unit)) for test in tests]
        return subprocess.run([python, "-m", "pytest", "-q", *names], cwd=unit).returncode == 0


def main() -> int:
    files = python_files()
    errors = syntax_errors(files)
    print(f"Python 파일 {len(files)}개, 문법 오류 {len(errors)}개", *errors, sep="\n  ", flush=True)

    units = defaultdict(list)
    for path in files:
        if path.name.startswith("test_") or path.name.endswith("_test.py"):
            units[unit_of(path)].append(path)
    failed = []
    for unit, tests in units.items():
        name = unit.relative_to(ROOT).as_posix()
        print(f"\n== {name}: 테스트 파일 {len(tests)}개", flush=True)
        if not run_unit(unit, tests):
            failed.append(name)
    print(f"\n테스트한 폴더 {len(units)}개, 실패 {len(failed)}개", *failed, sep="\n  ")
    return 1 if errors or failed else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
