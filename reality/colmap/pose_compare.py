"""LingBot 카메라 위치를 기존 COLMAP(restroom_s2)에 Sim3로 맞춰 차이를 잰다. COLMAP도 정답은 아니고 비교 기준일 뿐.
사용: python pose_compare.py <pred.npz> <colmap sparse/0> <out.png> [제목]
"""
import sys, numpy as np, pycolmap, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.rcParams["font.family"] = "NanumGothic"; plt.rcParams["axes.unicode_minus"] = False
d = np.load(sys.argv[1]); rec = pycolmap.Reconstruction(sys.argv[2])
print("COLMAP camera", [(c.model_name if hasattr(c, "model_name") else c.model, np.round(c.params, 3).tolist()) for c in rec.cameras.values()])
ref = {}
for im in rec.images.values():
    p = im.cam_from_world() if callable(im.cam_from_world) else im.cam_from_world
    ref[im.name] = np.vstack([p.matrix(), [0, 0, 0, 1]])
names = [str(n) for n in d["names"]]; keep = [i for i, n in enumerate(names) if n in ref]; names = [names[i] for i in keep]
w = np.tile(np.eye(4), (len(keep), 1, 1)); w[:, :3, :4] = d["w2c"][keep]
if str(d["fit"]) == "rot":  # 시계방향으로 돌린 카메라 좌표 → 원본 카메라 좌표 (돌린 x = -원본 y, 돌린 y = 원본 x)
    w = np.array([[0, 1, 0, 0], [-1, 0, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1.]]) @ w
A = np.linalg.inv(w); B = np.linalg.inv(np.stack([ref[n] for n in names]))
def sim3(X, Y):
    mx, my = X.mean(0), Y.mean(0); U, S, Vt = np.linalg.svd((Y - my).T @ (X - mx) / len(X)); D = np.eye(3); D[2, 2] = np.sign(np.linalg.det(U @ Vt))
    R = U @ D @ Vt; s = np.trace(np.diag(S) @ D) / ((X - mx) ** 2).sum(1).mean(); return s, R, my - s * R @ mx
s, R, t = sim3(A[:, :3, 3], B[:, :3, 3]); X = s * A[:, :3, 3] @ R.T + t; Y = B[:, :3, 3]
err = np.linalg.norm(X - Y, axis=1); RA = R @ A[:, :3, :3]
rot = np.degrees(np.arccos(np.clip((np.einsum("nij,nij->n", RA, B[:, :3, :3]) - 1) / 2, -1, 1)))
up = -B[:, :3, 1].mean(0); up /= np.linalg.norm(up); H = Y - np.outer(Y @ up, up); _, _, V = np.linalg.svd(H - H.mean(0)); e = V[:2]
ext = np.ptp(Y @ e[0]); vid = np.array([n.rsplit("_", 1)[0] for n in names])
print(f"n={len(names)} ATE_rmse={np.sqrt((err**2).mean())/ext*100:.2f}% median={np.median(err)/ext*100:.2f}% (방 긴 변 이동 범위 대비)  rot median={np.median(rot):.2f}deg max={rot.max():.1f}")
for v in sorted(set(vid)): m = vid == v; print(f"  {v:16s} n={m.sum():3d} pos {np.median(err[m])/ext*100:6.2f}%  rot {np.median(rot[m]):6.2f}deg")
fig, ax = plt.subplots(figsize=(11, 7), dpi=110); q, r = X @ e.T, Y @ e.T
for i, v in enumerate(["top-move", "down-move", "point1", "point2", "point3", "point4"]):
    m = np.array([x.startswith(v) if v[0] == "p" else x == v for x in vid]); c = f"C{i}"
    if m.any(): ax.plot(*r[m].T, "-", c=c, alpha=.35, lw=4); ax.plot(*q[m].T, ".-", c=c, ms=4, lw=.8, label=v)
ax.set_aspect("equal"); ax.legend(); ax.set_title((sys.argv[4] if len(sys.argv) > 4 else "") + "  (굵고 옅은 선 = COLMAP, 점선 = LingBot-Map)"); fig.tight_layout(); fig.savefig(sys.argv[3]); print("saved", sys.argv[3])
bad = np.where(err > .03 * ext)[0]; print("3% 넘게 어긋난 장수", len(bad), [f"{names[i]}:{err[i]/ext*100:.0f}%/{rot[i]:.0f}deg" for i in bad][:40])
