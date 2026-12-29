"""뷰어 초기 카메라용 메타데이터.
gsplat simple_trainer는 기본으로 COLMAP 좌표를 정규화(normalize_world_space)해서 학습하므로,
gsplat의 Parser로 같은 정규화를 적용한 카메라 포즈를 사용한다.
사용: python scene_meta.py <ckpt.pt> <data_dir(images/, sparse/0 포함)> <out.json> [indoor|object]
좌표는 OpenCV/COLMAP 규약(y-down) 그대로이며, 뷰어에서 X축 180도 회전해 y-up으로 맞춘다.
"""
import json, sys
import numpy as np
import torch

sys.path.insert(0, "/root/3dgs/gsplat/examples")
from datasets.colmap import Parser  # noqa: E402

ckpt, data_dir, out = sys.argv[1:4]
means = torch.load(ckpt, map_location="cpu", weights_only=False)["splats"]["means"].numpy()
parser = Parser(data_dir=data_dir, factor=1, normalize=True, test_every=8)
c2w = parser.camtoworlds  # (N, 4, 4), 열: x(right), y(down), z(forward), 위치
order = np.argsort(parser.image_names)
centers = c2w[:, :3, 3]
forwards = c2w[:, :3, 2]
downs = c2w[:, :3, 1]

# 모든 카메라 시선이 가장 가깝게 모이는 점(최소제곱) = 장면 중심
A = np.zeros((3, 3)); b = np.zeros(3)
for c, f in zip(centers, forwards):
    P = np.eye(3) - np.outer(f, f)
    A += P; b += P @ c
focus = np.linalg.solve(A, b)

# 눈높이 이동 영상(top-move)의 첫 사진이 있으면 그 시점에서, 없으면 이름순 첫 사진에서 시작
pref = [i for i in order if parser.image_names[i].startswith("top-move")]
cand = pref if pref else order
# 방 한가운데(모든 카메라 위치의 평균)에 가장 가까운 눈높이 카메라에서 시작 → 사방이 잘 찍힌 위치
mid = centers.mean(axis=0)
i0 = min(cand, key=lambda i: np.linalg.norm(centers[i] - mid))
first, fwd = centers[i0], forwards[i0]
target = first + fwd * np.linalg.norm(focus - first)
up = -downs.mean(axis=0); up /= np.linalg.norm(up)
# 실내(카메라가 바깥쪽을 봄) vs 물체 중심(카메라가 안쪽을 봄) 판별 → 뷰어 조작 방식 결정
centroid = centers.mean(axis=0)
indoor = bool(np.mean(np.sum(forwards * (centers - centroid), axis=1)) > 0)
if len(sys.argv) > 4:  # 4번째 인자로 강제 지정: indoor(제자리 둘러보기) / object(공전)
    indoor = sys.argv[4] == "indoor"
K = list(parser.Ks_dict.values())[0]
W, H = list(parser.imsize_dict.values())[0]
fovy = float(np.degrees(2 * np.arctan(H / (2 * K[1, 1]))))
fovy = min(fovy, 70.0)  # 세로 광각 영상이면 가로 모니터에서 과하게 넓어지므로 제한

# 뷰어 이동 제한용: 학습 카메라 위치(최대 300개)와 허용 반경
sub = centers[np.linspace(0, len(centers) - 1, min(300, len(centers))).astype(int)]
extent = float(np.linalg.norm(centers.max(0) - centers.min(0)))
json.dump({
    "cam_path": np.round(sub, 4).tolist(), "walk_radius": round(0.04 * extent, 4),
    "camera": first.tolist(), "target": target.tolist(), "up": up.tolist(),
    "focus": focus.tolist(), "fovy": fovy, "start_image": parser.image_names[i0],
    "indoor": indoor, "num_splats": int(means.shape[0]), "num_cameras": int(len(centers)),
}, open(out, "w"), indent=2)
print(open(out).read())
