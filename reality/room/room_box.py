"""방 상자 계산: 카메라 동선을 벽 방향(PCA)에 맞춘 직사각형 + 여유, 바닥~천장 높이
around_export.py / render_around.py 에서 같이 씀
"""
import numpy as np, torch
def room_frame(c2w):
    pos = c2w[:, :3, 3]; up = -c2w[:, :3, 1].mean(0); up /= np.linalg.norm(up)
    flat = pos - np.outer(pos @ up, up); mu = flat.mean(0)
    _, _, vt = np.linalg.svd(flat - mu, full_matrices=False)
    a1 = vt[0] - up * (vt[0] @ up); a1 /= np.linalg.norm(a1); a2 = np.cross(up, a1)
    P = np.stack([a1, a2], 1); xy = pos @ P; h = pos @ up
    return pos, up, P, xy, h
def keep_mask(means, c2w, margin=0.08, ceil=0.5, floor=1.2):
    """margin: 동선 바깥 여유(방 긴 변 대비), ceil/floor: 카메라 높이 범위 대비 위·아래 여유"""
    pos, up, P, xy, h = room_frame(c2w)
    lo, hi = xy.min(0), xy.max(0); m = margin * (hi - lo).max(); dh = h.max() - h.min()
    dev = means.device; f = lambda a: torch.tensor(np.asarray(a), dtype=torch.float32, device=dev)
    sxy = means @ f(P); sh = means @ f(up)
    inside = ((sxy >= f(lo - m)) & (sxy <= f(hi + m))).all(1)
    return inside & (sh < h.max() + ceil * dh) & (sh > h.min() - floor * dh)
