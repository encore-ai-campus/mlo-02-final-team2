# COLMAP 모델 → pose_compare.py 가 읽는 npz + 재투영 오차 중앙값
import sys, numpy as np, pycolmap
r = pycolmap.Reconstruction(sys.argv[1]); ims = sorted(r.images.values(), key=lambda i: i.name)
g = lambda im: (im.cam_from_world() if callable(im.cam_from_world) else im.cam_from_world).matrix()
np.savez(sys.argv[2], names=[i.name for i in ims], w2c=np.stack([g(i) for i in ims]), fit="colmap")
e = np.array([p.error for p in r.points3D.values()]); X = np.array([p.xyz for p in r.points3D.values()])
print("points", len(e), "err median/95%/99%", np.percentile(e, [50, 95, 99]).round(2), "far points", int((np.linalg.norm(X - np.median(X, 0), axis=1) > 50 * np.median(np.linalg.norm(X - np.median(X, 0), axis=1))).sum()))
