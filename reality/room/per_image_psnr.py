# 체크포인트로 모든 사진을 렌더해 영상별 PSNR 계산 (포즈가 틀린 사진 찾기)
import sys, os, numpy as np, torch, collections
sys.path.insert(0, "/root/3dgs/gsplat/examples")
from datasets.colmap import Parser, Dataset
from gsplat.rendering import rasterization
ckpt, data = sys.argv[1], sys.argv[2]
s = torch.load(ckpt, map_location="cuda", weights_only=False)["splats"]
p = Parser(data_dir=data, factor=1, normalize=True, test_every=8)
ds = Dataset(p, split="train"); dv = Dataset(p, split="val")
means, quats, scales, ops = s["means"], s["quats"], torch.exp(s["scales"]), torch.sigmoid(s["opacities"])
colors = torch.cat([s["sh0"], s["shN"]], 1)
res = collections.defaultdict(list)
for d in (ds, dv):
    for k in range(len(d)):
        it = d[k]; idx = d.indices[k]
        K = it["K"].cuda()[None]; c2w = it["camtoworld"].cuda()[None]; gt = it["image"].cuda() / 255
        H, W = gt.shape[:2]
        with torch.no_grad():
            r, _, _ = rasterization(means, quats, scales, ops, colors, torch.linalg.inv(c2w), K, W, H, sh_degree=3, rasterize_mode="antialiased")
        mse = ((r[0].clamp(0, 1) - gt) ** 2).mean().item()
        v = os.path.basename(p.image_names[idx]).rsplit("_", 1)[0]
        res[v].append((10 * np.log10(1 / mse), d is dv))
for v in sorted(res):
    a = np.array([x for x, _ in res[v]]); tr = np.array([x for x, t in res[v] if not t])
    print(f"{v:18s} n={len(a):3d} train-PSNR {tr.mean():5.2f}  min {a.min():5.2f}")
