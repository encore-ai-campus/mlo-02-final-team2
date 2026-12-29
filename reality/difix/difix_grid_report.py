"""그리드 결과 표·그래프. 사용: python difix_grid_report.py <all_scores.jsonl> <out_prefix>"""
import sys, json, collections
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
rows = [json.loads(l) for l in open(sys.argv[1])]; out = sys.argv[2]
base = {}; ft = []
for r in rows:
    if r["tag"] == "orig": base[r["tau"]] = r
    else: ft.append(r)
ft.sort(key=lambda r: (r["tau"], r["rank"], r["step"]))
md = ["| τ | rank | 스텝 | PSNR ↑ | LPIPS ↓ | 원본 Difix(같은 τ) PSNR / LPIPS |", "|---|---|---|---|---|---|"]
for r in ft:
    b = base.get(r["tau"]); md.append(f"| {r['tau']} | {r['rank']} | {r['step']} | {r['psnr_out']:.2f} | {r['lpips_out']:.3f} | {b['psnr_out']:.2f} / {b['lpips_out']:.3f} |")
best_p = max(ft, key=lambda r: r["psnr_out"]); best_l = min(ft, key=lambda r: r["lpips_out"])
md += ["", f"PSNR 최고: τ {best_p['tau']} rank {best_p['rank']} {best_p['step']}스텝 = {best_p['psnr_out']:.2f} / LPIPS {best_p['lpips_out']:.3f}",
       f"LPIPS 최고: τ {best_l['tau']} rank {best_l['rank']} {best_l['step']}스텝 = {best_l['lpips_out']:.3f} / PSNR {best_l['psnr_out']:.2f}"]
open(out + ".md", "w").write("\n".join(md)); print("\n".join(md))
fig, ax = plt.subplots(1, 2, figsize=(11, 4))
taus = sorted(base)
for R, c in [(8, "#2f6fb0"), (16, "#d9822b")]:
    for k, (key, lab) in enumerate([("psnr_out", "PSNR ↑"), ("lpips_out", "LPIPS ↓")]):
        best = [max((r for r in ft if r["tau"] == t and r["rank"] == R), key=lambda r: r["psnr_out"] if k == 0 else -r["lpips_out"], default=None) for t in taus]
        ax[k].plot(taus, [b[key] if b else None for b in best], "o-", color=c, label=f"rank {R} (best step)")
        ax[k].set_title(lab); ax[k].set_xlabel("τ (timestep)")
for k, key in enumerate(["psnr_out", "lpips_out"]):
    ax[k].plot(taus, [base[t][key] for t in taus], "s--", color="#7b8794", label="원본 Difix")
    ax[k].grid(alpha=.3); ax[k].legend()
plt.rcParams["font.family"] = "Noto Sans CJK KR"
plt.tight_layout(); plt.savefig(out + ".png", dpi=130); print("saved", out + ".png")
