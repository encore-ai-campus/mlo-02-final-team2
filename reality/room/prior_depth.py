"""단안 깊이(Depth Anything V2) 미리 계산: 이미지마다 상대 역깊이(disparity)를 npy로 저장
학습 때 COLMAP 점 깊이에 맞춰 크기·오프셋을 정해 '촘촘한 깊이 정답'으로 씀 (DN-Splatter 방식)
사용: python prior_depth.py <images_dir> <out_dir> [model]
"""
import sys, os, glob, numpy as np, torch
from PIL import Image
from transformers import AutoImageProcessor, AutoModelForDepthEstimation
src, out = sys.argv[1], sys.argv[2]; mid = sys.argv[3] if len(sys.argv) > 3 else "depth-anything/Depth-Anything-V2-Large-hf"
os.makedirs(out, exist_ok=True)
proc = AutoImageProcessor.from_pretrained(mid); model = AutoModelForDepthEstimation.from_pretrained(mid, torch_dtype=torch.float16).cuda().eval()
files = sorted(glob.glob(f"{src}/*.jpg") + glob.glob(f"{src}/*.png"))
for i, f in enumerate(files):
    im = Image.open(f).convert("RGB"); W, H = im.size
    x = proc(images=im, return_tensors="pt")["pixel_values"].cuda().half()
    with torch.no_grad(): d = model(pixel_values=x).predicted_depth[None].float()
    d = torch.nn.functional.interpolate(d, (H // 4, W // 4), mode="bilinear", align_corners=False)[0, 0]
    np.save(f"{out}/{os.path.splitext(os.path.basename(f))[0]}.npy", d.cpu().numpy().astype(np.float16))
    if i % 100 == 0: print(i, len(files), W, H, float(d.min()), float(d.max()), flush=True)
print("done", len(files))
