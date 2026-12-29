"""어라운드 뷰용 내보내기: 천장을 잘라낸 .compressed.ply + 시점 정보 json
사용: python around_export.py <ckpt.pt> <data_dir> <out_prefix>
 - 카메라 높이(눈높이·허리높이) 범위를 기준으로 그보다 일정 높이 위(천장·조명)의 가우시안을 제거
 - 창밖 풍경처럼 방 밖에 찍힌 가우시안도 제거 (카메라 동선 범위 + 여유)
 - 위에서 비스듬히 내려다볼 때 천장에 가리지 않게 하기 위함
"""
import os, sys, json, numpy as np, torch
sys.path.insert(0, "/root/3dgs/gsplat/examples")
from datasets.colmap import Parser
from gsplat import export_splats
ck, data, out = sys.argv[1], sys.argv[2], sys.argv[3]
p = Parser(data_dir=data, factor=1, normalize=True, test_every=8)
c2w = p.camtoworlds; pos = c2w[:, :3, 3]
up = -c2w[:, :3, 1].mean(0); up /= np.linalg.norm(up)
h = pos @ up; cut = h.max() + 0.5 * (h.max() - h.min())
s = torch.load(ck, map_location="cuda", weights_only=False)["splats"]
n0 = s["means"].shape[0]
mh = s["means"] @ torch.tensor(up, dtype=torch.float32, device="cuda")
op = torch.sigmoid(s["opacities"]); big = torch.exp(s["scales"]).max(1).values
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "room"))
from room_box import room_frame, keep_mask
_, _, P, cxy, _ = room_frame(c2w); lo, hi = cxy.min(0), cxy.max(0); e1 = P[:, 0]
op = torch.sigmoid(s["opacities"]); big = torch.exp(s["scales"]).max(1).values
keep = keep_mask(s["means"], c2w, 0.06) & (op > 0.005) & (big < torch.quantile(big, 0.995))
s = {k: v[keep] for k, v in s.items()}
export_splats(means=s["means"], scales=s["scales"], quats=s["quats"], opacities=s["opacities"],
              sh0=s["sh0"], shN=s["shN"], format="ply_compressed", save_to=out + ".around.compressed.ply")
export_splats(means=s["means"], scales=s["scales"], quats=s["quats"], opacities=s["opacities"],
              sh0=s["sh0"], shN=s["shN"], format="ply", save_to=out + ".around.ply")  # 고화질용 무압축
floor = h.min() - 0.6 * (h.max() - h.min())  # 허리높이 아래, 대략 바닥
center = ((lo + hi) / 2) @ P.T + up * floor
ext = float((hi - lo).max())
json.dump({"center": center.tolist(), "up": up.tolist(), "side": e1.tolist(),
           "radius": ext * 0.8, "height": ext * 1.1}, open(out + ".around.json", "w"))
print("around", int(keep.sum()), "/", n0, "cut at", round(float(cut), 3))
