#!/usr/bin/env bash
# LingBot-Map(1.0) 설치: 전용 venv + 공식 가중치. 기존 gsplat venv는 건드리지 않음
set -euo pipefail
export PATH=/root/.local/bin:/usr/local/bin:/usr/bin:/bin
cd /root/3dgs
[ -d lingbot-map ] || git clone --depth 1 https://github.com/Robbyant/lingbot-map.git
cd lingbot-map; git log -1 --format="%H %cd"
[ -d .venv ] || uv venv --python 3.10 .venv
. .venv/bin/activate
uv pip install torch==2.8.0 torchvision==0.23.0 --index-url https://download.pytorch.org/whl/cu128
uv pip install -e ".[vis]"
uv pip install flashinfer-python huggingface_hub ninja
python - <<'PY'
import torch; print(torch.__version__, torch.cuda.get_device_name())
from huggingface_hub import HfApi, hf_hub_download
for f in HfApi().model_info("robbyant/lingbot-map", files_metadata=True).siblings: print(f.rfilename, f.size)
print(hf_hub_download("robbyant/lingbot-map", "lingbot-map.pt", local_dir="ckpt"))
PY
echo INSTALL_OK
