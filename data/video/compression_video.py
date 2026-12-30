"""영상 폴더를 통째로 낮은 해상도로 다시 압축한다. fps·프레임은 원본 그대로 둔다(범용).

규칙
- 세로를 --height(기본 720)로 줄이고 가로는 비율에 맞춘다(scale=-2:H, 짝수로 맞춤).
  16:9 → 1280×720, 4:3 → 960×720
- fps·프레임 수는 그대로 둔다(-fps_mode passthrough). 라벨이 프레임 번호 기준이어도 그대로 쓸 수 있다.
  fps 표기가 불규칙한 영상(041의 60.1, 135.9 등)에서 ffmpeg 기본값은 프레임을 복제·삭제한다(예: 600 → 1383).
- 소리는 지운다(-an). 코덱 libx264, 기본 crf 23, preset veryfast.
- 결과는 언제나 .mp4다. 폴더 구성은 원본과 같다.
    원본  {src}/Y/BY/00050_H_A_BY_C1/00050_H_A_BY_C1.mp4
    결과  {dst}/Y/BY/00050_H_A_BY_C1/00050_H_A_BY_C1.mp4
- 원본은 읽기만 한다. 원본 삭제는 결과를 확인한 뒤 사람이 한다.

영상 1개 처리 순서
1. ffmpeg로 임시 파일(…mp4.part)에 저장
2. 점검: 프레임 수 = 원본 프레임 수, 세로 = --height
   원본 헤더에 프레임 수가 없는 형식(avi, mkv 등)은 패킷을 세어 구한다.
   잘린 원본은 헤더 수보다 덜 나오므로 여기서 걸린다.
3. 통과하면 정식 이름(.mp4)으로 바꾼다. 실패하면 .part를 지우고 오류로 남긴다.

이어 하기
- 끝난 영상은 {dst}/manifest.csv에 한 줄씩 바로 적는다(path = 원본 기준 상대경로).
- 다시 실행하면 manifest에 있는 영상은 건너뛴다. 중간에 끊긴 영상(.part)은 처음부터 다시 한다.
- 실패한 영상은 {dst}/errors.csv에 적는다(실행마다 새로 씀).

실행 (프로젝트 최상단에서)
  python -m data.video.compression_video --src <원본 폴더> --dst <결과 폴더> --limit 5     # 시험
  python -m data.video.compression_video --src <원본 폴더> --dst <결과 폴더>               # 전체

  예) 041 Training (2026-12-21 완료, 18,128개)
  python -m data.video.compression_video ^
    --src "data/dataset/041.낙상사고 위험동작 영상-센서 쌍 데이터/3.개방데이터/1.데이터/Training/01.원천데이터/영상2" ^
    --dst "data/dataset/041.낙상사고 위험동작 영상-센서 쌍 데이터/3.개방데이터/1.데이터/Training/01.원천데이터/영상_720p"
"""

from __future__ import annotations

import argparse
import csv
import os
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import av

# ---------------------------------------------------------------- 기본값
HEIGHT = 720
CRF = 23
PRESET = "veryfast"
EXTS = (".mp4",)
WORKERS = 4              # ffmpeg 하나가 이미 여러 코어를 쓴다
OUT_EXT = ".mp4"
TMP_SUFFIX = ".part"

# ---------------------------------------------------------------- 기록
MANIFEST_NAME = "manifest.csv"
ERRORS_NAME = "errors.csv"
COLUMNS = ["path", "src_bytes", "dst_bytes", "frames", "width", "height", "fps", "seconds"]


# ---------------------------------------------------------------- 영상 목록
def list_videos(src_dir: Path, exts: tuple[str, ...] = EXTS) -> list[str]:
    """원본 폴더 아래 영상의 상대경로 목록(정렬, '/' 구분). 확장자는 대소문자를 가리지 않는다.

    예) "Y/BY/00050_H_A_BY_C1/00050_H_A_BY_C1.mp4"
    """
    exts = tuple(e.lower() for e in exts)
    return sorted(
        p.relative_to(src_dir).as_posix()
        for p in src_dir.rglob("*")
        if p.is_file() and p.suffix.lower() in exts
    )


def out_rel(rel: str) -> str:
    """원본 상대경로 → 결과 상대경로(확장자만 .mp4로)."""
    return Path(rel).with_suffix(OUT_EXT).as_posix()


# ---------------------------------------------------------------- 영상 정보
def probe(path: Path) -> dict:
    """영상의 프레임 수·해상도·fps.

    헤더에 프레임 수가 없으면(0) 패킷을 세어 구한다(해독하지 않아 빠르다).
    반환: {"frames": int, "width": int, "height": int, "fps": float}
    """
    with av.open(str(path)) as container:
        s = container.streams.video[0]
        info = {
            "frames": int(s.frames),
            "width": int(s.codec_context.width),
            "height": int(s.codec_context.height),
            "fps": round(float(s.average_rate), 3) if s.average_rate else float("nan"),
        }
        if info["frames"] <= 0:
            info["frames"] = sum(1 for pkt in container.demux(s) if pkt.size)
    return info


# ---------------------------------------------------------------- 변환
def ffmpeg_cmd(src: Path, tmp: Path, height: int, crf: int, preset: str) -> list[str]:
    """영상 1개를 변환하는 ffmpeg 명령(리스트).

    -nostdin : 여러 개를 동시에 돌릴 때 키보드 입력과 엉키지 않게
    scale=-2:H : 세로 H, 가로는 비율 유지(짝수)
    -fps_mode passthrough : 프레임을 복제·삭제하지 않는다(라벨 프레임 번호 유지)
    -f mp4   : 임시 파일 확장자가 .part라서 형식을 직접 지정
    """
    return [
        "ffmpeg", "-nostdin", "-v", "error", "-y",
        "-i", str(src),
        "-an",
        "-vf", f"scale=-2:{height}",
        "-c:v", "libx264", "-crf", str(crf), "-preset", preset,
        "-pix_fmt", "yuv420p",
        "-fps_mode", "passthrough",
        "-f", "mp4", str(tmp),
    ]


def convert_one(rel: str, src_dir: Path, dst_dir: Path,
                height: int = HEIGHT, crf: int = CRF, preset: str = PRESET) -> dict:
    """영상 1개: 변환 → 점검 → 이름 확정. 실패해도 예외 대신 error를 담아 돌려준다.

    반환: COLUMNS의 값 + "error"(성공이면 "")
    """
    src = src_dir / rel
    dst = dst_dir / out_rel(rel)
    tmp = dst.with_name(dst.name + TMP_SUFFIX)
    row = {"path": rel}
    try:
        dst.parent.mkdir(parents=True, exist_ok=True)
        start = time.perf_counter()
        subprocess.run(ffmpeg_cmd(src, tmp, height, crf, preset), check=True, capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
        seconds = time.perf_counter() - start

        src_frames = probe(src)["frames"]
        info = probe(tmp)
        if info["frames"] != src_frames:
            raise ValueError(f"프레임 수 {info['frames']} (원본 {src_frames})")
        if info["height"] != height:
            raise ValueError(f"세로 {info['height']} (기대 {height})")

        os.replace(tmp, dst)
        row.update(info)
        row.update({
            "src_bytes": src.stat().st_size,
            "dst_bytes": dst.stat().st_size,
            "seconds": round(seconds, 2),
            "error": "",
        })
    except Exception as e:  # noqa: BLE001  영상 하나 실패로 전체를 멈추지 않는다
        tmp.unlink(missing_ok=True)
        msg = f"{type(e).__name__}: {e}"
        if isinstance(e, subprocess.CalledProcessError) and e.stderr:
            msg += " | " + e.stderr.strip()[-300:]
        row["error"] = msg
    return row


# ---------------------------------------------------------------- 전체
def load_done(dst_dir: Path) -> set[str]:
    """manifest.csv에 적힌(이미 끝난) 영상의 path 집합. 파일이 없거나 비었으면 빈 집합."""
    p = dst_dir / MANIFEST_NAME
    if not p.exists() or p.stat().st_size == 0:
        return set()
    with open(p, newline="", encoding="utf-8") as f:
        return {row["path"] for row in csv.DictReader(f)}


def convert_all(
    videos: list[str],
    src_dir: Path,
    dst_dir: Path,
    height: int = HEIGHT,
    crf: int = CRF,
    preset: str = PRESET,
    workers: int = WORKERS,
) -> None:
    """영상 목록을 변환한다. manifest에 있는 영상은 건너뛴다.

    manifest는 메인 스레드에서만 쓴다(as_completed로 결과를 받을 때마다 한 줄 + flush).
    """
    done = load_done(dst_dir)
    todo = [v for v in videos if v not in done]
    print(f"[압축] 대상 {len(videos)}개 / 이미 끝남 {len(videos) - len(todo)}개 "
          f"/ 이번에 {len(todo)}개 (세로 {height}, crf {crf}, workers={workers})")
    print(f"[압축] 저장 위치: {dst_dir}")
    if not todo:
        return

    dst_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = dst_dir / MANIFEST_NAME
    new_file = not manifest_path.exists() or manifest_path.stat().st_size == 0

    errors = []
    ok = 0
    start = time.perf_counter()
    report_every = max(1, min(1000, len(todo) // 20))

    with open(manifest_path, "a", newline="", encoding="utf-8") as f, \
            ThreadPoolExecutor(max_workers=workers) as pool:
        writer = csv.DictWriter(f, fieldnames=COLUMNS, extrasaction="ignore")
        if new_file:
            writer.writeheader()
            f.flush()

        futures = [pool.submit(convert_one, v, src_dir, dst_dir, height, crf, preset) for v in todo]
        for k, fut in enumerate(as_completed(futures), 1):
            row = fut.result()
            if row["error"]:
                errors.append(row)
                print(f"[압축] 실패 {row['path']}: {row['error']}")
            else:
                writer.writerow(row)
                f.flush()
                ok += 1

            if k % report_every == 0 or k == len(todo):
                elapsed = time.perf_counter() - start
                left = elapsed / k * (len(todo) - k)
                print(f"[압축] {k}/{len(todo)} ({k / len(todo):.1%}) "
                      f"경과 {elapsed / 60:.1f}분 / 남은 시간 약 {left / 60:.1f}분")

    errors_path = dst_dir / ERRORS_NAME
    if errors:
        with open(errors_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["path", "error"], extrasaction="ignore")
            writer.writeheader()
            writer.writerows(errors)
    else:
        errors_path.unlink(missing_ok=True)

    total = time.perf_counter() - start
    print(f"[압축] 끝: 성공 {ok}개 / 실패 {len(errors)}개 / {total / 60:.1f}분")
    if errors:
        print(f"[압축] 실패 목록: {errors_path}")


# ---------------------------------------------------------------- 실행
def main() -> None:
    parser = argparse.ArgumentParser(description="영상 폴더 → 세로 H로 다시 압축 (fps·프레임 유지)")
    parser.add_argument("--src", type=Path, required=True, help="원본 영상 폴더")
    parser.add_argument("--dst", type=Path, required=True, help="결과 폴더")
    parser.add_argument("--height", type=int, default=HEIGHT, help="결과 세로 길이 (가로는 비율 유지)")
    parser.add_argument("--crf", type=int, default=CRF, help="화질 (낮을수록 좋고 큼)")
    parser.add_argument("--preset", default=PRESET, help="x264 속도 설정")
    parser.add_argument("--ext", default=",".join(EXTS), help="찾을 확장자, 쉼표로 구분 (예: .mp4,.avi)")
    parser.add_argument("--limit", type=int, default=None, help="앞에서 N개만 (시험용)")
    parser.add_argument("--workers", type=int, default=WORKERS, help="동시에 돌릴 ffmpeg 수")
    args = parser.parse_args()

    if not args.src.exists():
        raise FileNotFoundError(f"원본 폴더가 없다: {args.src}")
    if args.src.resolve() == args.dst.resolve():
        raise ValueError("--src와 --dst가 같다")

    exts = tuple(e.strip() if e.strip().startswith(".") else "." + e.strip()
                 for e in args.ext.split(",") if e.strip())
    videos = list_videos(args.src, exts)
    if args.limit is not None:
        videos = videos[: args.limit]
    convert_all(videos, args.src, args.dst, args.height, args.crf, args.preset, args.workers)


if __name__ == "__main__":
    main()
