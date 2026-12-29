"""영상에서 학습용 프레임 추출: 구간마다 가장 선명한 프레임 1장을 고른다.
사용: python extract_frames.py <영상폴더> <출력 images 폴더>
- 이동 영상(*move*): 초당 3장 (0.33초 구간마다 가장 선명한 프레임)
- 고정 영상: 영상당 2장 (앞/뒤 절반에서 각각 가장 선명한 프레임)
선명도 = Laplacian 분산 (흔들림·초점 나간 프레임 제외용)
"""
import csv, os, sys
from pathlib import Path
import cv2

src, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
rows = []

def sharpness(img):
    g = cv2.cvtColor(cv2.resize(img, None, fx=0.5, fy=0.5), cv2.COLOR_BGR2GRAY)
    return cv2.Laplacian(g, cv2.CV_64F).var()

for video in sorted(src.glob("*.mp4")):
    cap = cv2.VideoCapture(str(video))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    moving = "move" in video.stem
    win = max(1, round(fps / 3)) if moving else max(1, n // 2)
    best, best_s, idx, picked = None, -1, 0, 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        s = sharpness(frame)
        if s > best_s:
            best, best_s, best_idx = frame, s, idx
        idx += 1
        if idx % win == 0:
            name = f"{video.stem}_{best_idx:05d}.jpg"
            cv2.imwrite(str(out / name), best, [cv2.IMWRITE_JPEG_QUALITY, 95])
            rows.append([video.name, name, best_idx, f"{best_idx / fps:.2f}", f"{best_s:.1f}"])
            picked += 1
            best, best_s = None, -1
    cap.release()
    print(f"{video.name}: {n} frames, {'move' if moving else 'fixed'}, picked {picked}")

with open(out.parent / "frames.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["video", "image", "frame", "time_s", "sharpness"])
    w.writerows(rows)
print("total", len(rows))
