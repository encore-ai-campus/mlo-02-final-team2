# COLMAP 매칭 결과에서 "대칭 때문에 잘못 이어진" 사진 쌍을 지운다 (영상 시간 순서 이용)
# 남기는 쌍:
#  - 같은 영상 안: 시간상 가까운 프레임(앞뒤 12장)만. 한 바퀴 도는 영상은 끝-처음도 연결
#  - top-move <-> down-move: 같은 동선이므로 영상 진행 비율이 비슷한 프레임끼리만 (±8%)
#  - 같은 포인트의 영상끼리(예: point3-top, point3-top-move): 모두
#  - 포인트 영상 <-> 이동 영상: 모두 (기하 검증된 것)
#  - 서로 다른 포인트끼리(예: point1 <-> point3): 삭제  ← 대칭으로 헷갈린 쌍
import sqlite3, sys, collections
db = sqlite3.connect(sys.argv[1]); WIN, TW = 12, 0.08
MODE = sys.argv[2] if len(sys.argv) > 2 else 'all'  # stage1: 이동 영상만
name = dict(db.execute("select image_id,name from images"))
vid = {i: n.rsplit("_", 1)[0] for i, n in name.items()}
byv = collections.defaultdict(list)
for i, n in sorted(name.items(), key=lambda x: x[1]): byv[vid[i]].append(i)
rank = {i: (k, len(l)) for v, l in byv.items() for k, i in enumerate(l)}
LOOP = {"top-move", "down-move"}
def point(v): return v.split("-")[0] if v.startswith("point") else None
def keep(a, b):
    va, vb = vid[a], vid[b]; (ra, na), (rb, nb) = rank[a], rank[b]
    if MODE == 'stage1' and not (va in LOOP and vb in LOOP): return False
    if va == vb:
        d = abs(ra - rb)
        return d <= WIN or (va in LOOP and na - d <= WIN)
    if {va, vb} == LOOP:
        return abs(ra / na - rb / nb) <= TW
    if MODE == 'stage1': return False
    pa, pb = point(va), point(vb)
    if pa and pb: return pa == pb
    return True
M = 2147483647; drop = []; kept = 0
for pid, rows in db.execute("select pair_id,rows from two_view_geometries"):
    a, b = pid // M, pid % M
    if rows == 0: continue
    if keep(a, b): kept += 1
    else: drop.append(pid)
for t in ("two_view_geometries", "matches"):
    db.executemany(f"delete from {t} where pair_id=?", [(p,) for p in drop])
db.commit(); print("kept", kept, "dropped", len(drop))
