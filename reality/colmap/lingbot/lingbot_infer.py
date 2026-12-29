"""LingBot-Map 1.0 으로 휴게실 사진의 카메라 위치·깊이 추정 (공식 demo.py 의 load_model/postprocess 재사용).
사용: python lingbot_infer.py <images 폴더> <out.npz> [--fit crop|full|pad|rot] [--order loop|name] [--only top-move] [--kf N] [--mode streaming|windowed]
 - fit crop: 공식 기본값(가로 518로 줄이고 세로 가운데 518만 사용), full: 세로 사진 전체를 294x518로 줄여 사용
 - fit pad: 세로 전체를 흰 여백으로 정사각형 518에 넣음, rot: 시계방향 90도 돌려 가로 사진(518x294)으로 넣음
 - 영상 순서: 한 바퀴 도는 top-move → down-move → point1..4 (스트리밍 모델이라 순서가 중요)
"""
import argparse, glob, os, sys, time
os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
sys.path.insert(0, "/root/3dgs/lingbot-map")
import numpy as np, torch
from PIL import Image
import demo
from lingbot_map.utils.load_fn import load_and_preprocess_images
a = argparse.ArgumentParser()
a.add_argument("images"); a.add_argument("out"); a.add_argument("--fit", default="crop"); a.add_argument("--only", default="")
a.add_argument("--kf", type=int, default=0); a.add_argument("--mode", default="streaming"); a.add_argument("--window_size", type=int, default=64)
a.add_argument("--sliding", type=int, default=64); a.add_argument("--scale", type=int, default=8); a.add_argument("--sdpa", action="store_true")
o = a.parse_args()
vid = lambda f: os.path.basename(f).rsplit("_", 1)[0]
RANK = ["top-move", "down-move"] + [f"point{i}-{k}" for i in (1, 2, 3, 4) for k in ("top-move", "top", "down")]
fs = [f for f in glob.glob(f"{o.images}/*.jpg") if not o.only or vid(f) in o.only.split(",")]
fs.sort(key=lambda f: (RANK.index(vid(f)), os.path.basename(f)))
W0, H0 = Image.open(fs[0]).size
if o.fit == "crop": ims = load_and_preprocess_images(fs, mode="crop", image_size=518, patch_size=14)
elif o.fit == "pad": ims = load_and_preprocess_images(fs, mode="pad", image_size=518, patch_size=14)
elif o.fit == "rot": ims = torch.stack([torch.from_numpy(np.asarray(Image.open(f).convert("RGB").transpose(Image.ROTATE_270).resize((518, 294), Image.BICUBIC)).copy()).permute(2, 0, 1).float() / 255 for f in fs])
else: ims = torch.stack([torch.from_numpy(np.asarray(Image.open(f).convert("RGB").resize((294, 518), Image.BICUBIC)).copy()).permute(2, 0, 1).float() / 255 for f in fs])
n = len(fs); kf = o.kf or max(1, (n + 319) // 320)
args = argparse.Namespace(mode=o.mode, image_size=518, patch_size=14, enable_3d_rope=True, max_frame_num=1024, kv_cache_sliding_window=o.sliding,
                          num_scale_frames=o.scale, use_sdpa=o.sdpa, camera_num_iterations=4, model_path="/root/3dgs/lingbot-map/ckpt/lingbot-map.pt")
t = time.time(); m = demo.load_model(args, "cuda"); m.aggregator = m.aggregator.to(dtype=torch.bfloat16); m.point_head = None; torch.cuda.empty_cache(); tl = time.time() - t
print(f"alloc after load {torch.cuda.memory_allocated()/1e9:.2f}GB free {torch.cuda.mem_get_info()[0]/1e9:.2f}GB"); print("input", tuple(ims.shape), "keyframe_interval", kf, f"load {tl:.0f}s"); t = time.time()
kw = dict(num_scale_frames=o.scale, keyframe_interval=kf, output_device=torch.device("cpu"))
if o.mode == "windowed": kw.update(window_size=o.window_size, overlap_keyframes=16)
with torch.no_grad(), torch.amp.autocast("cuda", dtype=torch.bfloat16):
    pred = (m.inference_windowed if o.mode == "windowed" else m.inference_streaming)(ims, **kw)
torch.cuda.synchronize(); dt = time.time() - t
pred, _ = demo.postprocess(pred, ims)
g = lambda k: pred[k].float().numpy()
np.savez(o.out, names=[os.path.basename(f) for f in fs], w2c=g("extrinsic"), K=g("intrinsic"), depth=g("depth")[..., 0].astype(np.float32),
         conf=g("depth_conf").astype(np.float32), fit=o.fit, size0=(W0, H0), sec=dt)
K = g("intrinsic"); fx, fy = np.median(K[:, 0, 0]), np.median(K[:, 1, 1])
if o.fit == "rot": fx, fy = fy, fx
sx, sy = {"crop": (518, 518), "full": (294, 518 * W0 / H0), "pad": (518 * W0 / H0, 518 * W0 / H0), "rot": (294, 518 * W0 / H0)}[o.fit]
print(f"focal(원본 픽셀) fx {fx*W0/sx:.0f} fy {fy*W0/sy:.0f}")
print("K median", np.median(K, 0).round(1).tolist(), "fx std", K[:, 0, 0].std().round(2))
print(f"INFER_SEC {dt:.1f} frames {n} fps {n/dt:.1f} peakGB {torch.cuda.max_memory_allocated()/1e9:.2f}")
