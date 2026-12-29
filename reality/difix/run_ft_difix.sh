REPO=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
cd /root; /root/3dgs/.venv/bin/python $REPO/reality/difix/ft_difix.py train restroom_s2_sparse4_7000 /root/3dgs/data/restroom_s2 /root/3dgs/results/difix_ft_s2 1500 2>&1 | grep --line-buffered -v -i warn
