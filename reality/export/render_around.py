"""어라운드 뷰 렌더: 천장을 자른 장면을 방 위에서 비스듬히 돌아가며 렌더 (이미지 4장 + 영상)
사용: python render_around.py <ckpt.pt> <data_dir> <out_prefix>
"""
import os, sys, numpy as np, torch, imageio.v2 as imageio, cv2
sys.path.insert(0, "/root/3dgs/gsplat/examples"); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "room"))
from datasets.colmap import Parser
from gsplat.rendering import rasterization
ck, data, out = sys.argv[1], sys.argv[2], sys.argv[3]
ELEV = float(sys.argv[4]) if len(sys.argv) > 4 else 0.75  # 방 크기 대비 카메라 높이
p = Parser(data_dir=data, factor=1, normalize=True, test_every=8)
from room_box import room_frame, keep_mask
MARGIN = float(sys.argv[5]) if len(sys.argv) > 5 else 0.08
DIST = float(sys.argv[6]) if len(sys.argv) > 6 else 0.55  # 방 중심에서 수평 거리(방 긴 변 대비)
pos, up, P, cxy, h = room_frame(p.camtoworlds); lo, hi = cxy.min(0), cxy.max(0)
e1, e2 = P[:, 0], P[:, 1]
s = torch.load(ck, map_location="cuda", weights_only=False)["splats"]
keep = keep_mask(s["means"], p.camtoworlds, MARGIN) & (torch.sigmoid(s["opacities"]) > 0.05)
s = {k: v[keep] for k, v in s.items()}
floor = h.min() - 0.6 * (h.max() - h.min())          # 허리높이 아래쪽, 대략 바닥
center = ((lo + hi) / 2) @ P.T + up * floor
ext = (hi - lo).max()
W, H = 1280, 720; f = W / (2 * np.tan(np.radians(30)))
K = torch.tensor([[f, 0, W / 2], [0, f, H / 2], [0, 0, 1]], dtype=torch.float32, device="cuda")[None]
colors = torch.cat([s["sh0"], s["shN"]], 1)
def look(eye, tgt):
    z = tgt - eye; z /= np.linalg.norm(z); x = np.cross(z, up); x /= np.linalg.norm(x); y = np.cross(z, x)
    c2w = np.eye(4); c2w[:3, 0], c2w[:3, 1], c2w[:3, 2], c2w[:3, 3] = x, y, z, eye; return c2w
frames = []
for k, a in enumerate(np.linspace(0, 2 * np.pi, 120, endpoint=False)):
    d = np.cos(a) * e1 + np.sin(a) * e2
    eye = center + up * ext * ELEV + d * ext * DIST
    vm = torch.tensor(np.linalg.inv(look(eye, center)), dtype=torch.float32, device="cuda")[None]
    with torch.no_grad():
        r, _, _ = rasterization(s["means"], s["quats"], torch.exp(s["scales"]), torch.sigmoid(s["opacities"]), colors, vm, K, W, H,
                                sh_degree=3, rasterize_mode="antialiased", backgrounds=torch.ones(1, 3, device="cuda") * 0.08)
    im = (r[0].clamp(0, 1).cpu().numpy() * 255).astype(np.uint8); frames.append(im)
    if k % 30 == 0: imageio.imwrite(f"{out}_{k // 30}.jpg", im, quality=90)
imageio.mimwrite(f"{out}.mp4", frames, fps=24, quality=8); print("ok", int(keep.sum()))
