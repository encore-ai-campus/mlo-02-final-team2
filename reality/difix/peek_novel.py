"""Difix 새 시점: 렌더(왼쪽) vs Difix 정리(오른쪽) 3쌍 미리보기. 사용: python peek_novel.py <run> <out.jpg>"""
import sys, glob, numpy as np
from PIL import Image
ds = sorted(glob.glob(f"/root/3dgs/results/{sys.argv[1]}/renders/novel/*/"), key=lambda p: int(p.rstrip('/').split('/')[-1]))
d = ds[-1]; n = len(glob.glob(d + "Fixed/*.png")); rows = []
for i in [n // 8, n // 2, n * 7 // 8]:
    a = Image.open(d + "Pred/%04d.png" % i).convert("RGB").resize((480, 270)); b = Image.open(d + "Fixed/%04d.png" % i).convert("RGB").resize((480, 270))
    rows.append(np.concatenate([np.array(a), np.array(b)], 1))
Image.fromarray(np.concatenate(rows, 0)).save(sys.argv[2], quality=85); print(d, n)
