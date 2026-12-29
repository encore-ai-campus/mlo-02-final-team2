"""gsplat simple_trainer 복사본 + 단안 깊이·법선 손실 (DN-Splatter 방식, 직접 구현)
 - 이미지마다 Depth Anything V2 역깊이를 COLMAP 점 깊이에 맞춰 크기·오프셋 정렬 → 촘촘한 깊이 정답
 - 렌더 깊이와 비교(상대 L1) + 두 깊이에서 구한 면 방향(법선)끼리 비교
 → 벽·바닥 색이 면 뒤쪽 가우시안이 아니라 실제 면 위에 붙도록 유도
"""
src = "/root/3dgs/gsplat/examples/simple_trainer.py"; dst = "/root/3dgs/gsplat/examples/simple_trainer_dn.py"
c = open(src).read()
def rep(old, new):
    global c; assert c.count(old) == 1, old; c = c.replace(old, new)
rep("    depth_lambda: float = 1e-2\n", """    depth_lambda: float = 1e-2
    # 단안 깊이·법선 손실
    mono_dir: str = ""
    mono_lambda: float = 0.1
    normal_lambda: float = 0.05
    mono_start: int = 1000
    mono_decay: int = 0  # 0이 아니면 이 스텝부터 끝까지 깊이·법선 가중치를 0으로 서서히 줄임
    # 방 상자 밖(수평) 가우시안을 학습 중 계속 투명 처리 → MCMC가 방 안으로 재배치
    room_crop: bool = False
    aniso_lambda: float = 0.0  # 길쭉한(바늘) 가우시안 억제: 가장 긴 축/중간 축 > aniso_max 이면 벌점
    aniso_max: float = 4.0
    room_margin: float = 0.03
""")
rep("                colors, depths = renders[..., 0:3], renders[..., 3:4]\n",
    "                colors, depths = renders[..., 0:3], renders[..., 3:4]\n                depth_map = depths\n")
rep("                loss += depthloss * cfg.depth_lambda\n", """                loss += depthloss * cfg.depth_lambda
                if cfg.mono_dir and step >= cfg.mono_start:
                    ml, nl = self._mono_loss(depth_map, grid, depths_gt, Ks, image_ids, height, width)
                    wd = 1.0 if not cfg.mono_decay or step < cfg.mono_decay else max(0.0, 1 - (step - cfg.mono_decay) / max(1, cfg.max_steps - cfg.mono_decay))
                    loss += wd * (cfg.mono_lambda * ml + cfg.normal_lambda * nl)
                    if cfg.aniso_lambda > 0:
                        ss = torch.exp(self.splats["scales"]).sort(1).values
                        loss += cfg.aniso_lambda * F.relu(ss[:, 2] / ss[:, 1].clamp_min(1e-8) - cfg.aniso_max).mean()
                    if step % 500 == 0: print(f"[mono] step {step} depth {ml.item():.4f} normal {nl.item():.4f}", flush=True)
""")
helper = '''
    def _mono_disp(self, image_ids):
        import os as _os
        if not hasattr(self, "_mono"): self._mono = {}
        name = self.parser.image_names[self.trainset.indices[int(image_ids[0])]]
        if name not in self._mono:
            a = np.load(_os.path.join(self.cfg.mono_dir, _os.path.splitext(name)[0] + ".npy")).astype(np.float32)
            self._mono[name] = torch.from_numpy(a).to(self.device)
        return self._mono[name]

    @staticmethod
    def _normals(D, K):
        # D [h,w] 깊이, K [3,3] → 카메라 좌표 3D 점 → 이웃 차분 외적 = 법선
        h, w = D.shape
        v, u = torch.meshgrid(torch.arange(h, device=D.device, dtype=D.dtype), torch.arange(w, device=D.device, dtype=D.dtype), indexing="ij")
        X = (u - K[0, 2]) / K[0, 0] * D; Y = (v - K[1, 2]) / K[1, 1] * D
        P = torch.stack([X, Y, D], -1)
        dx = P[1:-1, 2:] - P[1:-1, :-2]; dy = P[2:, 1:-1] - P[:-2, 1:-1]
        n = torch.cross(dx, dy, dim=-1); return F.normalize(n, dim=-1)

    def _mono_loss(self, depth_map, grid, depths_gt, Ks, image_ids, height, width):
        disp = self._mono_disp(image_ids)                       # [h4, w4]
        h4, w4 = disp.shape
        dsp = F.grid_sample(disp[None, None], grid, align_corners=True).reshape(-1)
        g = 1.0 / depths_gt.reshape(-1).clamp_min(1e-6)
        ok = torch.isfinite(g) & (dsp > 0)
        dsp, g = dsp[ok], g[ok]
        if dsp.numel() < 20: z = depth_map.sum() * 0; return z, z
        with torch.no_grad():
            keep = torch.ones_like(dsp, dtype=torch.bool)
            for _ in range(3):                                  # 튀는 점 버리며 크기·오프셋 맞춤
                A = torch.stack([dsp[keep], torch.ones_like(dsp[keep])], 1)
                sol = torch.linalg.lstsq(A, g[keep][:, None]).solution[:, 0]
                r = (sol[0] * dsp + sol[1] - g).abs(); keep = r <= torch.quantile(r, 0.8)
            ad = sol[0] * disp + sol[1]
            valid = ad > g.min() * 0.3
            D = 1.0 / ad.clamp_min(1e-6)
        # 렌더 깊이를 1/4 크기로 (평균)
        Dr = F.adaptive_avg_pool2d(depth_map[0].permute(2, 0, 1), (h4, w4))[0]
        valid = valid & (Dr > 1e-4)
        ml = ((Dr - D).abs() / D)[valid].mean()
        K4 = Ks[0].clone(); K4[0] *= w4 / width; K4[1] *= h4 / height
        nr = self._normals(Dr, K4); nm = self._normals(D, K4)
        v2 = valid[1:-1, 1:-1]
        nl = (1 - (nr * nm).sum(-1).abs())[v2].mean()
        return ml, nl

    @torch.no_grad()
    def eval('''
rep("\n    @torch.no_grad()\n    def eval(", helper)
rep("""            elif isinstance(self.cfg.strategy, MCMCStrategy):
                self.cfg.strategy.step_post_backward(""", """            elif isinstance(self.cfg.strategy, MCMCStrategy):
                if cfg.room_crop and step >= 500 and step % 100 == 0:
                    self._kill_outside(step)
                self.cfg.strategy.step_post_backward(""")
rep("    def _mono_disp(self, image_ids):", '''    @torch.no_grad()
    def _kill_outside(self, step):
        if not hasattr(self, "_box"):
            import sys as _s; _s.path.insert(0, "@ROOM_DIR@")
            from room_box import room_frame
            pos, up, P, xy, h = room_frame(self.parser.camtoworlds)
            lo, hi = xy.min(0), xy.max(0); m = self.cfg.room_margin * (hi - lo).max()
            f = lambda a: torch.tensor(np.asarray(a), dtype=torch.float32, device=self.device)
            self._box = (f(P), f(lo - m), f(hi + m))
        P, lo, hi = self._box
        xy = self.splats["means"] @ P
        out = ~(((xy >= lo) & (xy <= hi)).all(1))
        self.splats["opacities"].data[out] = -7.0
        if step % 2000 == 0: print(f"[room] step {step} outside {int(out.sum())}", flush=True)

    def _mono_disp(self, image_ids):''')
import pathlib
c = c.replace("@ROOM_DIR@", str(pathlib.Path(__file__).resolve().parents[1] / "room"))
open(dst, "w").write(c); print("written")
