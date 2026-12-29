"""Difix3D 학습기 복사본: 새 시점을 '학습 카메라를 점점 위로 올리고 방 가운데 바닥을 보게 기울인' 자세로 바꿈
(원래는 학습 카메라 → 검증 카메라 쪽으로만 옮김. 우리는 웹캠 자리·위에서 보는 각도가 필요)
"""
src = "/root/3dgs/Difix3D/examples/gsplat/simple_trainer_difix3d.py"
dst = "/root/3dgs/Difix3D/examples/gsplat/simple_trainer_difix3d_up.py"
c = open(src).read()
old = """            novel_poses = self.interpolator.shift_poses(self.current_novel_poses, self.parser.camtoworlds[self.valset.indices], distance=0.5)"""
new = """            novel_poses = self._lift_poses(step)"""
assert old in c; c = c.replace(old, new)
helper = '''
    def _lift_poses(self, step):
        import sys as _s; _s.path.insert(0, "@ROOM_DIR@")
        from room_box import room_frame
        allc = self.parser.camtoworlds
        pos, up, P, cxy, h = room_frame(allc); lo, hi = cxy.min(0), cxy.max(0); dh = h.max() - h.min()
        top = h.max() + 0.3 * dh; C = ((lo + hi) / 2) @ P.T + up * (h.min() - 0.6 * dh)
        k = [i - 1 for i in self.cfg.fix_steps].index(step) + 1; frac = k / len(self.cfg.fix_steps)
        base = allc[self.trainset.indices][::3]
        out = []
        for c2w in base:
            eye = c2w[:3, 3]; hc = eye @ up; eye = eye + up * frac * (top - hc)
            d = C - eye; d /= np.linalg.norm(d); z = (1 - frac) * c2w[:3, 2] + frac * d; z /= np.linalg.norm(z)
            x = np.cross(z, up); x /= np.linalg.norm(x); y = np.cross(z, x)
            m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, y, z, eye; out.append(m)
        print(f"[lift] stage {k} frac {frac:.2f} poses {len(out)}")
        return np.stack(out)

    @torch.no_grad()
    def fix(self, step: int):'''
c = c.replace("\n    @torch.no_grad()\n    def fix(self, step: int):", helper, 1)
import pathlib
c = c.replace("@ROOM_DIR@", str(pathlib.Path(__file__).resolve().parents[1] / "room"))
open(dst, "w").write(c); print("written")
