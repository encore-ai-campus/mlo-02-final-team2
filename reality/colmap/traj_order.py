import numpy as np
d = np.load("/root/3dgs/results/cam_xy.npz", allow_pickle=True); xy, f, vid = d["xy"], d["fxy"], d["vid"]
for v in ["top-move", "down-move"]:
    m = np.where(vid == v)[0]
    for k in m[::8]:
        print(v, k - m[0], xy[k].round(2), "yaw", int(np.degrees(np.arctan2(f[k][1], f[k][0]))))
