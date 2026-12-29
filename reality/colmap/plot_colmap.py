"""COLMAP 결과 시각화: 위에서 내려다본 3D 점 + 카메라 위치(영상별 색). 작업일지 캡처용.
사용: python plot_colmap.py <sparse/0> <out.png>
"""
import sys
import numpy as np
import pycolmap
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.family"] = "NanumGothic"
plt.rcParams["axes.unicode_minus"] = False

rec = pycolmap.Reconstruction(sys.argv[1])
pts = np.array([p.xyz for p in rec.points3D.values()])
cams, groups = [], []
for img in sorted(rec.images.values(), key=lambda i: i.name):
    pose = img.cam_from_world() if callable(img.cam_from_world) else img.cam_from_world
    R, t = pose.rotation.matrix(), pose.translation
    cams.append(-R.T @ t)
    groups.append(img.name.rsplit("_", 1)[0])
cams = np.array(cams)
# 바닥 평면 = 카메라 아래 방향 평균에 수직. 위에서 본 2D 좌표로 투영
downs = []
for img in rec.images.values():
    pose = img.cam_from_world() if callable(img.cam_from_world) else img.cam_from_world
    downs.append(pose.rotation.matrix().T @ np.array([0, 1.0, 0]))
up = -np.mean(downs, axis=0); up /= np.linalg.norm(up)
a = np.cross(up, [1, 0, 0]); a = a if np.linalg.norm(a) > 0.1 else np.cross(up, [0, 1, 0]); a /= np.linalg.norm(a)
b = np.cross(up, a)
proj = lambda X: np.stack([X @ a, X @ b], 1)
C0 = proj(cams); span = (C0.max(0) - C0.min(0)).max()
lo, hi = C0.min(0) - span, C0.max(0) + span  # 카메라 주변만 (창밖으로 튄 점 제외)
P = proj(pts); keep = np.all((P > lo - 0.5) & (P < hi + 0.5), axis=1)

fig, ax = plt.subplots(figsize=(9, 9), dpi=110)
ax.scatter(P[keep, 0], P[keep, 1], s=0.3, c="0.6", alpha=0.4, label=f"3D 점 {len(pts):,}개")
C = proj(cams)
for g in sorted(set(groups)):
    m = np.array(groups) == g
    ax.plot(C[m, 0], C[m, 1], "o-", ms=3, lw=1, label=f"{g} ({m.sum()})")
ax.set_xlim(lo[0], hi[0]); ax.set_ylim(lo[1], hi[1]); ax.set_aspect("equal"); ax.set_title(f"COLMAP 결과 (위에서 본 모습) · 등록 {len(cams)}장")
ax.legend(fontsize=7, loc="upper right", markerscale=2)
plt.rcParams["font.family"] = "NanumGothic"
fig.tight_layout(); fig.savefig(sys.argv[2])
print("saved", sys.argv[2])
