# 카메라 위치·바라보는 방향 분포 분석: 영상별 위치, 방 중심을 향하는 사진 수
import sys, os, numpy as np
sys.path.insert(0, "/root/3dgs/gsplat/examples")
from datasets.colmap import Parser
p = Parser(data_dir=sys.argv[1], factor=1, normalize=True, test_every=8)
c2w = p.camtoworlds; pos = c2w[:, :3, 3]; fwd = c2w[:, :3, 2]  # OpenCV: +z 가 바라보는 방향
names = [os.path.basename(n) for n in p.image_names]
vid = np.array([n.rsplit("_", 1)[0] for n in names])
# 바닥 평면: 카메라 up(-y) 평균으로 수직축 추정
up = -c2w[:, :3, 1].mean(0); up /= np.linalg.norm(up)
e1 = np.cross(up, [1, 0, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(up, e1)
xy = np.stack([pos @ e1, pos @ e2], 1); fxy = np.stack([fwd @ e1, fwd @ e2], 1)
fxy /= np.linalg.norm(fxy, axis=1, keepdims=True) + 1e-9
center = np.median(pts := (p.points @ np.stack([e1, e2], 1)), 0)
print("room center(xy)", center.round(2), "cam extent", np.ptp(xy, 0).round(2))
for v in sorted(set(vid)):
    m = vid == v; c = xy[m].mean(0); d = center - c; d /= np.linalg.norm(d)
    inward = (fxy[m] @ d > 0.5).sum()
    ang = np.degrees(np.arctan2(fxy[m][:, 1], fxy[m][:, 0]))
    print(f"{v:18s} n={m.sum():3d} pos={c.round(2)} inward(<60deg)={inward:3d}  yaw range {ang.min():6.0f}..{ang.max():5.0f}")
np.savez("/root/3dgs/results/cam_xy.npz", xy=xy, fxy=fxy, vid=vid, center=center, pts=pts)
