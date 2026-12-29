"""LingBot-Map 결과(npz, crop 방식)를 gsplat·COLMAP이 읽는 sparse 모델로 바꾼다.
사용: python lingbot_to_colmap.py <pred.npz> <out sparse/0> <database.db> [사진당 점 수=400, 0이면 포즈만]
 - 카메라는 같은 폰이므로 1대, 초점거리는 사진별 추정값의 중앙값
 - 점은 LingBot 깊이를 신뢰도 상위 절반 픽셀에서 무작위로 뽑아 3D로 올린 것. depth_loss 가 쓰도록 그 사진의 관측으로 등록
"""
import os, sys, sqlite3, numpy as np, pycolmap
from PIL import Image
from scipy.spatial.transform import Rotation as Rot
d = np.load(sys.argv[1]); out = sys.argv[2]; n = int(sys.argv[4]) if len(sys.argv) > 4 else 400; os.makedirs(out, exist_ok=True)
assert str(d["fit"]) == "crop"
ids = {k: i for i, k in sqlite3.connect(sys.argv[3]).execute("select image_id,name from images")}
W, H = map(int, d["size0"]); s = W / 518; f = float(np.median(d["K"][:, [0, 1], [0, 1]])) * s
y0 = (round(H / s / 14) * 14 - 518) // 2; sy = H / (round(H / s / 14) * 14)   # 공식 전처리와 같은 가운데 자르기
rng = np.random.default_rng(0); L, P = [], []; pid = 0
from scipy.spatial import cKDTree
C = np.stack([-w[:, :3].T @ w[:, 3] for w in d["w2c"]]); tree = cKDTree(C); near = 0.03 * np.ptp(C, 0).max()  # 어떤 카메라에든 이보다 가까운 점은 버림(렌더 깊이≈0 → 학습 NaN)
for i, nm in enumerate(map(str, d["names"])):
    w = d["w2c"][i]; R, t = w[:, :3], w[:, 3]; q = Rot.from_matrix(R).as_quat(); obs = []
    if n:
        dep, c = d["depth"][i], d["conf"][i]; ok = np.flatnonzero((c > np.median(c)).ravel() & (dep.ravel() > 0)); pk = rng.choice(ok, n, replace=False)
        v, u = np.unravel_index(pk, dep.shape); z = dep.ravel()[pk]; px, py = (u + .5) * s, (v + y0 + .5) * sy
        X = (np.stack([(px - W / 2) / f * z, (py - H / 2) / f * z, z], 1) - t) @ R
        far = tree.query(X)[0] > near; X, px, py = X[far], px[far], py[far]
        rgb = np.asarray(Image.open(f"/root/3dgs/data/restroom/images/{nm}").convert("RGB"))[py.astype(int), px.astype(int)]
        for k in range(len(X)):
            pid += 1; obs.append(f"{px[k]:.2f} {py[k]:.2f} {pid}"); P.append(f"{pid} {X[k,0]:.6f} {X[k,1]:.6f} {X[k,2]:.6f} {rgb[k,0]} {rgb[k,1]} {rgb[k,2]} 1.0 {ids[nm]} {k}")
    L.append(f"{ids[nm]} {q[3]:.9f} {q[0]:.9f} {q[1]:.9f} {q[2]:.9f} {t[0]:.9f} {t[1]:.9f} {t[2]:.9f} 1 {nm}\n{' '.join(obs)}")
open(f"{out}/cameras.txt", "w").write(f"1 OPENCV {W} {H} {f:.4f} {f:.4f} {W/2} {H/2} 0 0 0 0\n")
open(f"{out}/images.txt", "w").write("\n".join(L) + "\n"); open(f"{out}/points3D.txt", "w").write("\n".join(P) + "\n")
r = pycolmap.Reconstruction(); r.read_text(out); r.write_binary(out)
for x in ("cameras", "images", "points3D", "rigs", "frames"):
    if os.path.exists(f"{out}/{x}.txt"): os.remove(f"{out}/{x}.txt")
print(r.summary(), "focal", round(f, 1))
