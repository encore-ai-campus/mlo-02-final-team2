# 영상별 프레임 몇 장을 한 줄로 붙인 비교 시트
import sys, os, glob, cv2, numpy as np
d, out, vids = sys.argv[1], sys.argv[2], sys.argv[3].split(",")
rows = []
for v in vids:
    fs = sorted(glob.glob(f"{d}/{v}_*.jpg")); pick = [fs[int(i)] for i in np.linspace(0, len(fs) - 1, 6)]
    ims = [cv2.resize(cv2.imread(f), (180, 320)) for f in pick]
    row = np.concatenate(ims, 1); cv2.putText(row, v, (5, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 255), 2); rows.append(row)
cv2.imwrite(out, np.concatenate(rows, 0)); print(out)
