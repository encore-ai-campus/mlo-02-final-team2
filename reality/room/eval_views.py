"""평가용 고정 시점 렌더: 웹캠 자리(방 높은 모서리 4곳) + 위에서 비스듬히 2곳 + 방 가운데 서서 2곳
같은 시점으로 모델끼리 비교하려고 씀. 정답 사진이 없는 시점이라 화면 비교 + 바늘 비율로 판단.
사용: python eval_views.py <ckpt.pt> <data_dir> <out_prefix> [label]
"""
import os, sys, numpy as np, torch, imageio.v2 as imageio, cv2
sys.path.insert(0, "/root/3dgs/gsplat/examples"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from datasets.colmap import Parser
from gsplat.rendering import rasterization
from room_box import room_frame, keep_mask
ck, data, out = sys.argv[1], sys.argv[2], sys.argv[3]; label = sys.argv[4] if len(sys.argv) > 4 else ""
p = Parser(data_dir=data, factor=1, normalize=True, test_every=8)
pos, up, P, cxy, h = room_frame(p.camtoworlds); lo, hi = cxy.min(0), cxy.max(0)
e1, e2 = P[:, 0], P[:, 1]; ext = (hi - lo).max(); dh = h.max() - h.min()
s = torch.load(ck, map_location="cuda", weights_only=False)["splats"]
import os; OPMIN = float(os.environ.get("OPMIN", "0.05")); BG = float(os.environ.get("BG", "0.08"))
keep = keep_mask(s["means"], p.camtoworlds, 0.06) & (torch.sigmoid(s["opacities"]) > OPMIN)
s = {k: v[keep] for k, v in s.items()}
sc = torch.exp(s["scales"]); ss = sc.sort(1).values; ratio = ss[:, 2] / ss[:, 1].clamp_min(1e-9)
needle = float((ratio > 6).float().mean())
floor = h.min() - 0.6 * dh; cxy0 = (lo + hi) / 2
to3 = lambda xy, hh: xy @ P.T + up * hh
W, H = 960, 540; f = W / (2 * np.tan(np.radians(35)))
K = torch.tensor([[f, 0, W / 2], [0, f, H / 2], [0, 0, 1]], dtype=torch.float32, device="cuda")[None]
colors = torch.cat([s["sh0"], s["shN"]], 1)
def look(eye, tgt):
    z = tgt - eye; z /= np.linalg.norm(z); x = np.cross(z, up); x /= np.linalg.norm(x); y = np.cross(z, x)
    c2w = np.eye(4); c2w[:3, 0], c2w[:3, 1], c2w[:3, 2], c2w[:3, 3] = x, y, z, eye; return c2w
views = []; inset = 0.03 * ext; top = h.max() + 0.3 * dh
for sx, sy in [(0, 0), (1, 0), (1, 1), (0, 1)]:           # 웹캠 자리: 높은 모서리 → 방 가운데 바닥
    cxy = np.array([lo[0] + inset if sx == 0 else hi[0] - inset, lo[1] + inset if sy == 0 else hi[1] - inset])
    views.append((f"corner{sx}{sy}", look(to3(cxy, top), to3(cxy0, floor))))
for a in [0.25, 2.2]:                                      # 위에서 비스듬히
    d = np.cos(a) * e1 + np.sin(a) * e2
    views.append((f"above{a}", look(to3(cxy0, floor) + up * ext * 0.9 + d * ext * 0.5, to3(cxy0, floor))))
mid = h.mean()                                              # 방 가운데 서서 긴 변 양쪽
views.append(("mid+", look(to3(cxy0, mid), to3(cxy0, mid) + e1)))
views.append(("mid-", look(to3(cxy0, mid), to3(cxy0, mid) - e1)))
ims = []
for name, c2w in views:
    vm = torch.tensor(np.linalg.inv(c2w), dtype=torch.float32, device="cuda")[None]
    with torch.no_grad():
        r, _, _ = rasterization(s["means"], s["quats"], sc, torch.sigmoid(s["opacities"]), colors, vm, K, W, H,
                                sh_degree=3, rasterize_mode="antialiased", backgrounds=torch.ones(1, 3, device="cuda") * BG)
    im = (r[0].clamp(0, 1).cpu().numpy() * 255).astype(np.uint8).copy()
    cv2.putText(im, name, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 0), 2); ims.append(im)
grid = np.concatenate([np.concatenate(ims[i:i + 2], 1) for i in range(0, 8, 2)], 0)
grid = cv2.resize(grid, (grid.shape[1] // 2 * 2 // 2, grid.shape[0] // 2))
cv2.putText(grid, f"{label}  needle(long/mid>6) {needle*100:.1f}%  N={int(keep.sum())}", (10, grid.shape[0] - 12), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
imageio.imwrite(f"{out}_grid.jpg", grid, quality=88)
for (name, _), im in zip(views, ims): imageio.imwrite(f"{out}_{name}.jpg", im, quality=90)
print(f"needle {needle:.4f} N {int(keep.sum())}")
