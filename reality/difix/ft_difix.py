"""Difix(nvidia/difix_ref)를 우리 방 데이터로 LoRA 파인튜닝
입력 = 허술한 3D(사진 1/4로 학습)의 렌더, 정답 = 실제 사진, 참조 = 가장 가까운 학습 사진
사용: python ft_difix.py train <sparse_run> <data_dir> <out_dir> [steps]
      python ft_difix.py eval  <sparse_run> <data_dir> <out_dir>     (원본 Difix vs 파인튜닝, 안 쓴 쌍으로 비교)
"""
import sys, os, glob, json, random, math, numpy as np, torch, torch.nn.functional as Fn
sys.path.insert(0, "/root/3dgs/Difix3D/src")
from PIL import Image
from peft import LoraConfig, inject_adapter_in_model
from pipeline_difix import DifixPipeline
import lpips

mode, run, data, out = sys.argv[1:5]; STEPS = int(sys.argv[5]) if len(sys.argv) > 5 else 1500
RANK = int(os.environ.get("RANK_LORA", 16)); LR = float(os.environ.get("LR", 1e-4)); K = 4
TAU = int(os.environ.get("TAU", 199))  # Difix 1스텝 시점(학습·추론 같은 값)
EVAL_AT = [int(x) for x in os.environ.get("EVAL_AT", "").split(",") if x]  # 비우면 500스텝마다
SEED = int(os.environ.get("SEED", 0)); random.seed(SEED); torch.manual_seed(SEED); np.random.seed(SEED)
W_MSE, W_LPIPS, BATCH = 1.0, 1.0, 1  # 고정값 (리포트 기록용)
os.makedirs(out, exist_ok=True); dev = "cuda"
names = sorted(os.listdir(os.path.join(data, "images")))
rend = sorted(glob.glob(f"/root/3dgs/results/{run}/renders/val_step*_*.png"))
val_idx = [i for i in range(len(names)) if i % K != 0]
assert len(rend) == len(val_idx), (len(rend), len(val_idx))
pairs = []
for r, i in zip(rend, val_idx):
    j = int(round(i / K) * K); j = min(j, (len(names) - 1) // K * K)
    pairs.append(dict(render=r, gt_idx=i, ref=os.path.join(data, "images", names[j])))
random.Random(0).shuffle(pairs); n_test = 30
test, train = pairs[:n_test], pairs[n_test:]
H, W = 576, 1024

def load(p):
    im = Image.open(p["render"]).convert("RGB"); w2 = im.width // 2
    gt, rd = im.crop((0, 0, w2, im.height)), im.crop((w2, 0, im.width, im.height))
    ref = Image.open(p["ref"]).convert("RGB")
    t = lambda x: torch.from_numpy(np.asarray(x.resize((W, H), Image.LANCZOS))).permute(2, 0, 1).float() / 127.5 - 1
    return t(rd), t(gt), t(ref)

pipe = DifixPipeline.from_pretrained("nvidia/difix_ref", trust_remote_code=True).to(dev)
pipe.set_progress_bar_config(disable=True)
unet, vae, sched = pipe.unet, pipe.vae, pipe.scheduler
with torch.no_grad():
    emb = pipe.encode_prompt("remove degradation", dev, 1, False)[0]
sched.set_timesteps(timesteps=[TAU], device=dev); T = sched.timesteps[0]
sf = vae.config.scaling_factor

def fix(rd, ref):  # rd, ref: [3,H,W] in [-1,1] → [3,H,W]
    x = torch.stack([rd, ref]).to(dev)
    lat = vae.encode(x).latent_dist.sample() * sf
    npred = unet(lat, T, encoder_hidden_states=emb.repeat(2, 1, 1), return_dict=False)[0]
    lat2 = sched.step(npred, T, lat, return_dict=False)[0]
    vae.decoder.incoming_skip_acts = vae.encoder.current_down_blocks
    return vae.decode(lat2 / sf, return_dict=False)[0][0].clamp(-1, 1)

def add_lora():
    cfg = LoraConfig(r=RANK, lora_alpha=RANK, init_lora_weights="gaussian",
                     target_modules=["to_q", "to_k", "to_v", "to_out.0", "conv1", "conv2", "proj_in", "proj_out"])
    inject_adapter_in_model(cfg, unet)
    for n, p in unet.named_parameters(): p.requires_grad = "lora_" in n
    # gaussian init → B=0 이 아닐 수 있으니 B를 0으로 (시작점 = 원본 Difix)
    for n, p in unet.named_parameters():
        if "lora_B" in n: torch.nn.init.zeros_(p)

def psnr(a, b): return float(-10 * torch.log10(((a - b) / 2).pow(2).mean()))
lp = lpips.LPIPS(net="vgg").to(dev).eval()

def evaluate(tag, step=0):
    unet.eval(); res = []; torch.manual_seed(1234)  # 채점마다 같은 난수(VAE 샘플링)
    os.makedirs(f"{out}/eval_{tag}", exist_ok=True)
    with torch.no_grad(), torch.autocast("cuda", dtype=torch.bfloat16):
        for k, p in enumerate(test):
            rd, gt, ref = load(p); o = fix(rd, ref).float().cpu()
            res.append((psnr(rd, gt), psnr(o, gt), float(lp(rd[None].to(dev), gt[None].to(dev))), float(lp(o[None].to(dev), gt[None].to(dev)))))
            if k < 6:
                c = torch.cat([rd, o, gt], 2); Image.fromarray(((c.permute(1, 2, 0).numpy() + 1) * 127.5).clip(0, 255).astype(np.uint8)).resize((1536, 288)).save(f"{out}/eval_{tag}/{k:02d}.jpg", quality=88)
    r = np.array(res).mean(0)
    with open(f"{out}/scores.jsonl", "a") as fh:
        fh.write(json.dumps(dict(tag=tag, tau=TAU, rank=RANK, alpha=RANK, step=step, lr=LR, batch=BATCH, w_mse=W_MSE, w_lpips=W_LPIPS, psnr_in=r[0], psnr_out=r[1], lpips_in=r[2], lpips_out=r[3])) + "\n")
    print(f"[{tag}] render PSNR {r[0]:.2f} LPIPS {r[2]:.3f} -> fixed PSNR {r[1]:.2f} LPIPS {r[3]:.3f}", flush=True)
    return r

if mode == "eval":
    evaluate("orig")
    add_lora(); unet.load_state_dict(torch.load(f"{out}/lora.pt"), strict=False); evaluate("ft"); sys.exit()

print("pairs train", len(train), "test", len(test), flush=True)
base = evaluate("orig")
add_lora()
unet.enable_gradient_checkpointing()
try: vae.enable_gradient_checkpointing()
except Exception as e: print("vae ckpt off", e)
params = [p for p in unet.parameters() if p.requires_grad]
print("trainable M", sum(p.numel() for p in params) / 1e6, flush=True)
opt = torch.optim.AdamW(params, lr=LR, weight_decay=1e-2)
CROP = int(os.environ.get("CROP", 384)); step = 0; hist = []
while step < STEPS:
    random.shuffle(train)
    for p in train:
        unet.train(); rd, gt, ref = load(p)
        if random.random() < 0.5: rd, gt, ref = rd.flip(2), gt.flip(2), ref.flip(2)
        x0 = random.randint(0, W - CROP); y0 = random.randint(0, H - CROP); sl = lambda t: t[:, y0:y0 + CROP, x0:x0 + CROP]   # 정사각 조각만 학습해 메모리 절약 (참조도 같은 영역)
        rd, gt, ref = sl(rd), sl(gt), sl(ref)
        with torch.autocast("cuda", dtype=torch.bfloat16):
            o = fix(rd, ref)
        o = o.float(); g = gt.to(dev)
        loss = W_MSE * Fn.mse_loss(o, g) + W_LPIPS * lp(o[None], g[None]).mean()
        opt.zero_grad(set_to_none=True); loss.backward(); torch.nn.utils.clip_grad_norm_(params, 1.0); opt.step()
        lr = LR * min(1, (step + 1) / 100) * 0.5 * (1 + math.cos(math.pi * step / STEPS))
        for gr in opt.param_groups: gr["lr"] = lr
        hist.append(loss.item()); step += 1
        if step % 50 == 0: print(f"step {step}/{STEPS} loss {np.mean(hist[-50:]):.4f} mem {torch.cuda.max_memory_allocated()/1e9:.1f}GB", flush=True)
        if (step in EVAL_AT) if EVAL_AT else (step % 500 == 0 or step == STEPS):
            sd = {n: v for n, v in unet.state_dict().items() if "lora_" in n}
            torch.save(sd, f"{out}/lora_s{step}.pt"); torch.save(sd, f"{out}/lora.pt")
            evaluate(f"s{step}", step)
        if step >= STEPS: break
