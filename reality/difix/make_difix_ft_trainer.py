# Difix3D 학습기 사본에 "우리 방 맞춤 LoRA" 불러오기를 추가 (환경변수 DIFIX_LORA=lora.pt 경로)
src = "/root/3dgs/Difix3D/examples/gsplat/simple_trainer_difix3d.py"
dst = "/root/3dgs/Difix3D/examples/gsplat/simple_trainer_difix3d_ft.py"
s = open(src).read()
old = '        self.difix.to("cuda")\n'
assert s.count(old) == 1
new = old + '''        import os as _os
        if _os.environ.get("DIFIX_LORA"):
            from peft import LoraConfig, inject_adapter_in_model
            _r = int(_os.environ.get("RANK_LORA", 16))
            inject_adapter_in_model(LoraConfig(r=_r, lora_alpha=_r, target_modules=["to_q", "to_k", "to_v", "to_out.0", "conv1", "conv2", "proj_in", "proj_out"]), self.difix.unet)
            _miss = self.difix.unet.load_state_dict(torch.load(_os.environ["DIFIX_LORA"], map_location="cuda"), strict=False)
            self.difix.unet.half().to("cuda")
            print("[difix-ft] LoRA loaded, unexpected:", len(_miss.unexpected_keys), flush=True)
'''
s = s.replace(old, new)
_t = 'timesteps=[199]'
assert s.count(_t) == 1
s = s.replace(_t, 'timesteps=[int(__import__("os").environ.get("DIFIX_T", 199))]')  # 학습과 같은 τ로 추론
open(dst, "w").write(s); print("wrote", dst)
