"""내려받은 커넥터 중 Spark 에 이미 없는 것만 jars 폴더에 넣는다.

같은 라이브러리가 두 버전 들어가면 어느 쪽이 쓰일지 정해지지 않아 실행 중에 오류가 날 수 있다.
"""

import re
import shutil
import sys
from pathlib import Path

# Spark 에 든 RoaringBitmap 1.x 가 같은 클래스를 이미 갖고 있다.
SKIP = {"shims"}
REQUIRED = ("delta-spark", "delta-storage", "kafka-clients", "spark-sql-kafka", "commons-pool2")


def artifact(file_name: str) -> str:
    """'delta-storage-4.5.0.jar' 에서 'delta-storage' 만 꺼낸다."""
    return re.sub(r"-\d+\..*\.jar$", "", file_name)


def main(source: Path, target: Path) -> None:
    bundled = {artifact(path.name) for path in target.glob("*.jar")}
    added = []
    for path in sorted(source.glob("*.jar")):
        # Ivy 는 파일 이름 앞에 '조직이름_' 을 붙인다.
        file_name = path.name.split("_", 1)[1]
        name = artifact(file_name)
        if name in bundled or name in SKIP:
            print(f"건너뜀 {file_name}")
            continue
        shutil.copy2(path, target / file_name)
        added.append(name)
        print(f"추가   {file_name}")

    missing = [name for name in REQUIRED if not any(item.startswith(name) for item in added)]
    if missing:
        sys.exit(f"필요한 라이브러리가 없습니다: {missing}")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
