"""사진마다 유리(창문·유리문·유리벽) 영역 마스크 만들기.
GroundingDINO(글자로 물체 찾기) -> SAM2(찾은 상자 안을 픽셀 단위로 오리기) -> 합쳐서 PNG 저장 (흰색 = 유리)
사용: python glass_masks.py <images 폴더> <출력 폴더> [최대 장수] [미리보기 폴더]
"""
import sys, os, glob
import numpy as np
import torch
from PIL import Image
from tqdm import tqdm
from transformers import AutoProcessor, AutoModelForZeroShotObjectDetection, Sam2Model, Sam2Processor

img_dir, out_dir = sys.argv[1], sys.argv[2]
limit = int(sys.argv[3]) if len(sys.argv) > 3 else 0
prev_dir = sys.argv[4] if len(sys.argv) > 4 else None
os.makedirs(out_dir, exist_ok=True)
if prev_dir:
    os.makedirs(prev_dir, exist_ok=True)

dev = "cuda"
DINO = "IDEA-Research/grounding-dino-base"
SAM = "facebook/sam2.1-hiera-large"
dproc = AutoProcessor.from_pretrained(DINO)
dmodel = AutoModelForZeroShotObjectDetection.from_pretrained(DINO).to(dev).eval()
sproc = Sam2Processor.from_pretrained(SAM)
smodel = Sam2Model.from_pretrained(SAM).to(dev).eval()
PROMPT = "glass window. glass door. glass wall. window."

paths = sorted(glob.glob(os.path.join(img_dir, "*.jpg")))
if limit:
    paths = paths[:: max(1, len(paths) // limit)][:limit]
cover = []
for p in tqdm(paths):
    img = Image.open(p).convert("RGB")
    with torch.no_grad():
        inp = dproc(images=img, text=PROMPT, return_tensors="pt").to(dev)
        out = dmodel(**inp)
        det = dproc.post_process_grounded_object_detection(
            out, inp.input_ids, threshold=0.3, text_threshold=0.25, target_sizes=[img.size[::-1]])[0]
    boxes = det["boxes"].cpu().tolist()
    mask = np.zeros((img.height, img.width), bool)
    if boxes:
        with torch.no_grad():
            sin = sproc(images=img, input_boxes=[boxes], return_tensors="pt").to(dev)
            sout = smodel(**sin, multimask_output=False)
            m = sproc.post_process_masks(sout.pred_masks.cpu(), sin["original_sizes"].cpu())[0]
        mask = m.squeeze(1).any(0).numpy()
    cover.append(mask.mean())
    name = os.path.splitext(os.path.basename(p))[0] + ".png"
    Image.fromarray((mask * 255).astype(np.uint8)).save(os.path.join(out_dir, name))
    if prev_dir:
        a = np.array(img).astype(np.float32)
        a[mask] = a[mask] * 0.4 + np.array([0, 160, 255]) * 0.6
        Image.fromarray(a.astype(np.uint8)).resize((img.width // 3, img.height // 3)).save(
            os.path.join(prev_dir, name.replace(".png", ".jpg")), quality=85)
print(f"done {len(paths)} images, glass coverage mean {np.mean(cover):.1%}")
