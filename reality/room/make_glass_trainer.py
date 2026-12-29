"""gsplat simple_trainer.py 를 복사해 유리 마스크를 쓰는 simple_trainer_glass.py 를 만든다.
 - 유리 픽셀은 색 오차 비중을 glass_weight(기본 0.3)로 낮춤 → 반사 때문에 허공에 가우시안이 생기는 것 억제
 - 유리 위에 찍힌 COLMAP 점(반사된 가짜 깊이일 수 있음)은 깊이 맞추기에서 제외
마스크: <data_dir>/glass_masks/<사진이름>.png (흰색=유리), 왜곡 보정은 사진과 똑같이 적용
"""
src = "/root/3dgs/gsplat/examples/simple_trainer.py"
dst = "/root/3dgs/gsplat/examples/simple_trainer_glass.py"
c = open(src).read()

def rep(old, new):
    global c
    assert c.count(old) == 1, old[:60]
    c = c.replace(old, new)

rep("    depth_lambda: float = 1e-2\n",
    "    depth_lambda: float = 1e-2\n"
    "    # 유리 픽셀의 색 오차 비중 (1이면 보통, 0이면 무시)\n"
    "    glass_weight: float = 0.3\n")

# 학습 시작 전 유리 마스크를 왜곡 보정해서 메모리에 올림
G = [
    "self.glass = {}",
    "_gdir = os.path.join(cfg.data_dir, 'glass_masks')",
    "for _i, _name in enumerate(self.parser.image_names):",
    "    _p = os.path.join(_gdir, os.path.splitext(os.path.basename(_name))[0] + '.png')",
    "    if not os.path.exists(_p):",
    "        continue",
    "    _m = imageio.imread(_p)",
    "    _cid = self.parser.camera_ids[_i]",
    "    if len(self.parser.params_dict[_cid]) > 0:",
    "        _m = cv2.remap(_m, self.parser.mapx_dict[_cid], self.parser.mapy_dict[_cid], cv2.INTER_NEAREST)",
    "        _x, _y, _w, _h = self.parser.roi_undist_dict[_cid]",
    "        _m = _m[_y:_y + _h, _x:_x + _w]",
    "    self.glass[_i] = torch.from_numpy(_m > 127)",
    "print(f'glass masks loaded: {len(self.glass)}')",
]
_ind = " " * 12
rep(_ind + "self.trainset = Dataset(", "".join(_ind + l + "\n" for l in G) + _ind + "self.trainset = Dataset(")

rep("            if masks is not None:\n                # Exclude masked pixels",
    "            _gidx = self.trainset.indices[int(data['image_id'][0])]\n"
    "            _glass = self.glass.get(int(_gidx))\n"
    "            if _glass is not None:\n"
    "                _glass = _glass.to(device)[None]\n"
    "            if _glass is not None and masks is None:\n"
    "                _w = 1.0 - (1.0 - cfg.glass_weight) * _glass.float()\n"
    "                l1loss = (l1_loss(colors, pixels) * _w[..., None]).sum() / (_w.sum() * 3)\n"
    "                colors_ssim = colors\n"
    "                pixels_ssim = pixels\n"
    "            elif masks is not None:\n                # Exclude masked pixels")

rep("            if cfg.depth_loss:\n                # query depths from depth map\n",
    "            if cfg.depth_loss and _glass is not None:\n"
    "                _px = points[0, :, 0].long().clamp(0, _glass.shape[2] - 1)\n"
    "                _py = points[0, :, 1].long().clamp(0, _glass.shape[1] - 1)\n"
    "                _keep = ~_glass[0, _py, _px]\n"
    "                points = points[:, _keep]\n"
    "                depths_gt = depths_gt[:, _keep]\n"
    "            if cfg.depth_loss:\n                # query depths from depth map\n")

for mod in ("import cv2", "import imageio"):
    if mod not in c:
        c = mod + "\n" + c
open(dst, "w").write(c)
print("written", dst)
