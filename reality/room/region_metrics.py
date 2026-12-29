# 검증 렌더(실제|렌더 붙인 이미지)를 유리 영역 / 유리 아닌 영역으로 나눠 PSNR 계산
import sys, os, glob, numpy as np, imageio.v2 as imageio, cv2
sys.path.insert(0, "/root/3dgs/gsplat/examples")
from datasets.colmap import Parser
data, runs = sys.argv[1], sys.argv[2:]
p = Parser(data_dir=data, factor=1, normalize=True, test_every=8)
val = [i for i in range(len(p.image_names)) if i % 8 == 0]
masks = []
for i in val:
    m = imageio.imread(os.path.join(data, "glass_masks", os.path.splitext(os.path.basename(p.image_names[i]))[0] + ".png"))
    cid = p.camera_ids[i]
    if len(p.params_dict[cid]) > 0:
        m = cv2.remap(m, p.mapx_dict[cid], p.mapy_dict[cid], cv2.INTER_NEAREST)
        x, y, w, h = p.roi_undist_dict[cid]; m = m[y:y+h, x:x+w]
    masks.append(m > 127)
def psnr(a, b, m):
    mse = ((a - b) ** 2)[m].mean(); return 10 * np.log10(1 / mse)
for r in runs:
    if not glob.glob(f"{r}/renders/val_step*_*.png"): print(os.path.basename(r), "no val renders"); continue
    st = sorted({int(os.path.basename(x).split("_")[1][4:]) for x in glob.glob(f"{r}/renders/val_step*_*.png")})[-1]; fs = sorted(glob.glob(f"{r}/renders/val_step{st}_*.png"))
    g, n, a = [], [], []
    for f, m in zip(fs, masks):
        im = imageio.imread(f)[..., :3].astype(np.float32) / 255; W = im.shape[1] // 2
        gt, rd = im[:, :W], im[:, W:]
        if m.shape != gt.shape[:2]: m = cv2.resize(m.astype(np.uint8), (gt.shape[1], gt.shape[0]), interpolation=cv2.INTER_NEAREST) > 0
        a.append(psnr(gt, rd, np.ones_like(m)))
        if m.sum() > 1000: g.append(psnr(gt, rd, m))
        if (~m).sum() > 1000: n.append(psnr(gt, rd, ~m))
    print(f"{os.path.basename(r)}: all {np.mean(a):.2f} | glass {np.mean(g):.2f} ({len(g)} imgs) | non-glass {np.mean(n):.2f}")
