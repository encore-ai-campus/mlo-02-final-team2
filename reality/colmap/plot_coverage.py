# 위에서 본 카메라 위치·방향 그림 (영상별 색)
import sys, numpy as np, cv2
d = np.load("/root/3dgs/results/cam_xy.npz", allow_pickle=True); xy, f, vid, pts = d["xy"], d["fxy"], d["vid"], d["pts"]
W, H = 1100, 600; S = 0.8 * min(W / np.ptp(xy[:, 0]), H / np.ptp(xy[:, 1])); o = np.array([W / 2, H / 2]) - (xy.min(0) + xy.max(0)) / 2 * S
img = np.full((H, W, 3), 255, np.uint8)
for q in pts[::3]:
    u = (q * S + o).astype(int)
    if 0 <= u[0] < W and 0 <= u[1] < H: img[u[1], u[0]] = (180, 180, 180)
cols = {"top-move": (200, 120, 0), "down-move": (0, 150, 0), "point1": (0, 0, 220), "point2": (200, 0, 200), "point3": (0, 140, 255), "point4": (0, 200, 200)}
for k, c in cols.items():
    m = np.array([v.startswith(k) if k.startswith("point") else v == k for v in vid])
    for a, b in zip(xy[m], f[m]):
        p0 = tuple((a * S + o).astype(int)); p1 = tuple((a * S + o + b * 25).astype(int))
        cv2.arrowedLine(img, p0, p1, c, 1, tipLength=0.3)
for i, (k, c) in enumerate(cols.items()):
    cv2.putText(img, k, (10, 25 + i * 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, c, 2)
cv2.imwrite(sys.argv[1], img); print("ok")
