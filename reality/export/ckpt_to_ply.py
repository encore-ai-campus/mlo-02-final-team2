"""gsplat simple_trainer 체크포인트(.pt)를 .ply로 내보내기.
사용: python ckpt_to_ply.py <ckpt.pt> <out.ply> [ply|ply_compressed] [clean]
clean: 거의 투명하거나 비정상적으로 큰 가우시안(허공에 뜬 노이즈 원인)을 빼고 내보냄
"""
import sys
import torch
from gsplat import export_splats

ckpt_path, out_path = sys.argv[1], sys.argv[2]
fmt = sys.argv[3] if len(sys.argv) > 3 else "ply"
clean = len(sys.argv) > 4 and sys.argv[4] == "clean"
s = torch.load(ckpt_path, map_location="cuda", weights_only=False)["splats"]
n0 = s["means"].shape[0]
if clean:
    op = torch.sigmoid(s["opacities"])
    big = torch.exp(s["scales"]).max(dim=1).values
    keep = (op > float(__import__("os").environ.get("OPMIN", 0.005))) & (big < torch.quantile(big, 0.995))  # 0.05는 벽 얼룩을 만들어서 0.005로 낮춤
    s = {k: v[keep] for k, v in s.items()}
export_splats(
    means=s["means"], scales=s["scales"], quats=s["quats"],
    opacities=s["opacities"], sh0=s["sh0"], shN=s["shN"],
    format=fmt, save_to=out_path,
)
print("saved", out_path, s["means"].shape[0], "/", n0, "splats")
