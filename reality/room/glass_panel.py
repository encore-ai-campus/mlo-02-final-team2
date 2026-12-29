"""유리 판 붙이기: 뭉개진 유리 가우시안을 지우고, 실제 사진에서 모은 유리 그림을 납작한 가우시안 판으로 끼워 넣음
1) 방 4개 벽 평면 찾기 (가우시안 밀도 봉우리)
2) 학습 사진의 유리 마스크 픽셀을 벽 평면에 쏘아 색을 평균 → 벽마다 유리 텍스처 (여러 사진 평균이라 자연스럽게 간유리처럼 흐림)
3) 텍스처가 있는 벽 구역의 기존 가우시안(벽 면 ~ 바깥쪽) 삭제
4) 텍셀마다 납작한 가우시안 1개 추가
사용: python glass_panel.py <ckpt> <data_dir> <out_ckpt> [blur_px=6]
"""
import sys, os, numpy as np, torch, imageio.v2 as imageio, cv2
sys.path.insert(0, "/root/3dgs/gsplat/examples"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from datasets.colmap import Parser
from room_box import room_frame
ck, data, out = sys.argv[1], sys.argv[2], sys.argv[3]; BLUR = int(sys.argv[4]) if len(sys.argv) > 4 else 6
p = Parser(data_dir=data, factor=1, normalize=True, test_every=8)
c2w = p.camtoworlds; pos, up, P, cxy, h = room_frame(c2w); lo, hi = cxy.min(0), cxy.max(0); ext = (hi - lo).max(); dh = h.max() - h.min()
st = torch.load(ck, map_location="cuda", weights_only=False); s = st["splats"]
mu = s["means"].detach().cpu().numpy(); op = 1 / (1 + np.exp(-s["opacities"].detach().cpu().numpy()))
xy = mu @ P; hh = mu @ up
band = (op > 0.3) & (hh > h.min() - 2 * dh) & (hh < h.max() + 2 * dh)
walls = []  # (axis k, side sign, offset d): 벽 위의 점 x는 xy[k] == d
for k in range(2):
    for sgn, edge in [(-1, lo[k]), (1, hi[k])]:
        a, b = (edge - 0.4 * ext, edge + 0.05 * ext) if sgn < 0 else (edge - 0.05 * ext, edge + 0.4 * ext)
        v = xy[band, k]; v = v[(v > a) & (v < b)]
        hist, eg = np.histogram(v, bins=int((b - a) / (ext / 300)))
        hist = np.convolve(hist, np.ones(3) / 3, "same"); d = (eg[hist.argmax()] + eg[hist.argmax() + 1]) / 2
        walls.append((k, sgn, d)); print(f"wall axis{k} side{sgn:+d} at {d:.3f} (cam edge {edge:.3f}, ext {ext:.3f})")
# 벽 좌표계: u = 벽 따라(다른 축), v = 위쪽
TEX = ext / 600                                   # 텍셀 크기
hmin, hmax = h.min() - 2.5 * dh, h.max() + 2.5 * dh
def wall_uv_range(k): o = 1 - k; return lo[o] - 0.3 * ext, hi[o] + 0.3 * ext
texs = []
for k, sgn, d in walls:
    u0, u1 = wall_uv_range(k); W = int((u1 - u0) / TEX); H = int((hmax - hmin) / TEX)
    texs.append(dict(k=k, sgn=sgn, d=d, u0=u0, W=W, H=H, acc=np.zeros((H, W, 3)), w=np.zeros((H, W))))
step = 2; idx = range(0, len(p.image_names), step)
for n, i in enumerate(idx):
    name = os.path.splitext(os.path.basename(p.image_names[i]))[0]
    mp = os.path.join(data, "glass_masks", name + ".png")
    if not os.path.exists(mp): continue
    img = imageio.imread(p.image_paths[i])[..., :3]; m = imageio.imread(mp)
    if m.ndim == 3: m = m[..., 0]
    cid = p.camera_ids[i]; K = p.Ks_dict[cid].copy()
    if len(p.params_dict[cid]) > 0:
        img = cv2.remap(img, p.mapx_dict[cid], p.mapy_dict[cid], cv2.INTER_LINEAR); m = cv2.remap(m, p.mapx_dict[cid], p.mapy_dict[cid], cv2.INTER_NEAREST)
        x, y, w_, h_ = p.roi_undist_dict[cid]; img = img[y:y + h_, x:x + w_]; m = m[y:y + h_, x:x + w_]
    f = 4; img = cv2.resize(img, (img.shape[1] // f, img.shape[0] // f), interpolation=cv2.INTER_AREA); m = cv2.resize(m, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_NEAREST)
    m = cv2.erode((m > 127).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    K = K / f; K[2, 2] = 1
    vs, us = np.nonzero(m)
    if len(us) < 50: continue
    rays = np.stack([(us + .5 - K[0, 2]) / K[0, 0], (vs + .5 - K[1, 2]) / K[1, 1], np.ones_like(us, float)], 1) @ c2w[i][:3, :3].T
    rays /= np.linalg.norm(rays, axis=1, keepdims=True); o = c2w[i][:3, 3]
    col = img[vs, us].astype(np.float64) / 255
    rx, ox = rays @ P, o @ P; rh, oh = rays @ up, o @ up
    best_t = np.full(len(us), np.inf); best_w = np.full(len(us), -1)
    for wi, T in enumerate(texs):
        k = T["k"]; t = (T["d"] - ox[k]) / np.where(np.abs(rx[:, k]) < 1e-6, 1e-6, rx[:, k])
        ok = (t > 0) & (t < best_t); best_t[ok] = t[ok]; best_w[ok] = wi
    for wi, T in enumerate(texs):
        sel = best_w == wi
        if sel.sum() == 0: continue
        t = best_t[sel]; k = T["k"]; oo = 1 - k
        uu = ((ox[oo] + t * rx[sel, oo]) - T["u0"]) / TEX; vv = ((hmax - (oh + t * rh[sel])) / TEX)
        cosang = np.abs(rx[sel, k])                   # 벽을 정면으로 볼수록 가중치 큼
        ui, vi = uu.astype(int), vv.astype(int); ok = (ui >= 0) & (ui < T["W"]) & (vi >= 0) & (vi < T["H"])
        wgt = cosang[ok] ** 6
        np.add.at(T["acc"], (vi[ok], ui[ok]), col[sel][ok] * wgt[:, None]); np.add.at(T["w"], (vi[ok], ui[ok]), wgt)
    if n % 40 == 0: print("img", n, len(idx), flush=True)
new_mu, new_col, new_q, new_sc = [], [], [], []
kill = np.zeros(len(mu), bool)
for T in texs:
    k, sgn, d = T["k"], T["sgn"], T["d"]; oo = 1 - k
    wmap = cv2.GaussianBlur(T["w"], (0, 0), 2); cov = wmap > 0.02 * max(wmap.max(), 1e-9)
    cov = cv2.morphologyEx(cov.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)) > 0
    if cov.sum() < 200: print("wall", k, sgn, "no glass"); continue
    tex = T["acc"] / np.maximum(T["w"], 1e-9)[..., None]
    # 빈 텍셀 채우고 블러 (간유리 느낌)
    num = cv2.GaussianBlur(T["acc"], (0, 0), 0.7 + BLUR); den = cv2.GaussianBlur(T["w"], (0, 0), 0.7 + BLUR)
    tex = num / np.maximum(den, 1e-9)[..., None]
    imageio.imwrite(out + f"_tex_w{k}{'p' if sgn > 0 else 'm'}.jpg", (np.clip(tex * cov[..., None], 0, 1) * 255).astype(np.uint8))
    vi, ui = np.nonzero(cov)
    e_k, e_o = P[:, k], P[:, oo]
    pts = np.outer(np.full(len(ui), d), e_k) + np.outer(T["u0"] + (ui + .5) * TEX, e_o) + np.outer(hmax - (vi + .5) * TEX, up)
    new_mu.append(pts); new_col.append(tex[vi, ui])
    # 회전: 가우시안 로컬 x→e_o, y→up, z→e_k(벽 법선)
    R = np.stack([e_o, up, np.cross(e_o, up)], 1)
    if np.linalg.det(R) < 0: R[:, 2] *= -1
    qw = np.sqrt(max(1e-9, 1 + R[0, 0] + R[1, 1] + R[2, 2])) / 2
    q = np.array([qw, (R[2, 1] - R[1, 2]) / (4 * qw), (R[0, 2] - R[2, 0]) / (4 * qw), (R[1, 0] - R[0, 1]) / (4 * qw)])
    new_q.append(np.tile(q, (len(ui), 1))); new_sc.append(np.tile([TEX * 0.8, TEX * 0.8, TEX * 0.05], (len(ui), 1)))
    # 삭제: 이 벽의 유리 구역에 투영되는 기존 가우시안 중 벽면 안쪽 2% ~ 바깥 전부
    sd = (xy[:, k] - d) * sgn                          # +면 바깥
    uu = ((mu @ e_o) - T["u0"]) / TEX; vv = (hmax - hh) / TEX
    ui2, vi2 = uu.astype(int), vv.astype(int); inb = (ui2 >= 0) & (ui2 < T["W"]) & (vi2 >= 0) & (vi2 < T["H"])
    covd = cv2.dilate(cov.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    hit = np.zeros(len(mu), bool); hit[inb] = covd[vi2[inb], ui2[inb]]
    kk = hit & (sd > -0.02 * ext); kill |= kk
    print(f"wall axis{k} side{sgn:+d}: glass texels {len(ui)}, removed {int(kk.sum())}")
keep = torch.from_numpy(~kill).cuda()
ns = {kk_: v[keep] for kk_, v in s.items()}
mu_n = torch.tensor(np.concatenate(new_mu), dtype=torch.float32, device="cuda")
C0 = 0.28209479177387814; rgb = torch.tensor(np.concatenate(new_col), dtype=torch.float32, device="cuda").clamp(0, 1)
add = {"means": mu_n, "quats": torch.tensor(np.concatenate(new_q), dtype=torch.float32, device="cuda"),
       "scales": torch.log(torch.tensor(np.concatenate(new_sc), dtype=torch.float32, device="cuda")),
       "opacities": torch.full((len(mu_n),), 3.0, device="cuda"),
       "sh0": ((rgb - 0.5) / C0)[:, None, :], "shN": torch.zeros((len(mu_n),) + tuple(s["shN"].shape[1:]), device="cuda")}
for kk_ in ns: ns[kk_] = torch.cat([ns[kk_], add[kk_].to(ns[kk_].dtype)], 0)
st["splats"] = ns; torch.save(st, out); print("saved", out, "removed", int(kill.sum()), "added", len(mu_n))
