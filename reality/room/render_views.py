# 지정한 사진들의 카메라 위치에서 렌더해 [실제 | 렌더] 비교 이미지 생성
import sys, os, numpy as np, torch, cv2
sys.path.insert(0, "/root/3dgs/gsplat/examples")
from datasets.colmap import Parser, Dataset
from gsplat.rendering import rasterization
from PIL import Image, ImageDraw, ImageFont
ckpt, data, out, names = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4].split(",")
label = sys.argv[5] if len(sys.argv) > 5 else "렌더"
s = torch.load(ckpt, map_location="cuda", weights_only=False)["splats"]
p = Parser(data_dir=data, factor=1, normalize=True, test_every=8)
ds = Dataset(p, split="train"); dv = Dataset(p, split="val")
look = {}
for d in (ds, dv):
    for k, i in enumerate(d.indices): look[os.path.basename(p.image_names[i])] = (d, k)
colors = torch.cat([s["sh0"], s["shN"]], 1); rows = []
for n in names:
    d, k = look[n]; it = d[k]; gt = it["image"].numpy().astype(np.uint8); H, W = gt.shape[:2]
    with torch.no_grad():
        r, _, _ = rasterization(s["means"], s["quats"], torch.exp(s["scales"]), torch.sigmoid(s["opacities"]), colors,
                                torch.linalg.inv(it["camtoworld"].cuda()[None]), it["K"].cuda()[None], W, H, sh_degree=3, rasterize_mode="antialiased")
    rd = (r[0].clamp(0, 1).cpu().numpy() * 255).astype(np.uint8)
    psnr = 10 * np.log10(1 / (((rd / 255.0 - gt / 255.0) ** 2).mean()))
    row = cv2.resize(np.concatenate([gt, rd], 1), (W * 2 // 3, H // 3))
    im = Image.fromarray(row); dr = ImageDraw.Draw(im); f = ImageFont.truetype("/usr/share/fonts/truetype/nanum/NanumGothic.ttf", 26)
    dr.rectangle([0, 0, W * 2 // 3, 34], fill=(0, 0, 0)); dr.text((8, 3), "실제 사진", font=f, fill=(255, 255, 0)); dr.text((W // 3 + 8, 3), f"{label}  PSNR {psnr:.1f}", font=f, fill=(255, 255, 0))
    rows.append(np.array(im))
Image.fromarray(np.concatenate(rows, 0)).save(out, quality=90); print(out)
