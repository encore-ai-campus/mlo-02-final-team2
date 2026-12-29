# Difix3D gsplat 트레이너를 RTX 5080 16GB에 맞게 수정
#  1) Difix를 fp16으로 올려 GPU 메모리 절약
#  2) 노이즈 제거는 긴 변 1024px로 줄여서 하고 원래 크기로 되돌림 (원본 해상도면 메모리 초과로 장당 80초)
#  3) 렌더 이미지(왜곡 보정 후 크기)와 참조 사진 크기를 맞춤
p = "/root/3dgs/Difix3D/examples/gsplat/simple_trainer_difix3d.py"
c = open(p).read()
c = c.replace('DifixPipeline.from_pretrained("nvidia/difix_ref", trust_remote_code=True)',
              'DifixPipeline.from_pretrained("nvidia/difix_ref", trust_remote_code=True, torch_dtype=torch.float16)')
old = """            ref_image = Image.open(ref_image_paths[i]).convert("RGB").resize(image.size)
            output_image = self.difix(prompt="remove degradation", image=image, ref_image=ref_image, num_inference_steps=1, timesteps=[199], guidance_scale=0.0).images[0].resize(image.size)"""
new = """            s = 1024 / max(image.size); small = (int(image.size[0] * s) // 8 * 8, int(image.size[1] * s) // 8 * 8)
            ref_image = Image.open(ref_image_paths[i]).convert("RGB").resize(small, Image.LANCZOS)
            output_image = self.difix(prompt="remove degradation", image=image.resize(small, Image.LANCZOS), ref_image=ref_image, num_inference_steps=1, timesteps=[199], guidance_scale=0.0).images[0].resize(image.size)"""
assert old in c, "pattern"
c = c.replace(old, new)
c = c.replace('        for i in tqdm.trange(0, len(novel_poses), desc="Fixing artifacts..."):',
              '        torch.cuda.empty_cache()\n        for i in tqdm.trange(0, len(novel_poses), desc="Fixing artifacts..."):')
open(p, "w").write(c)
print("patched", c.count("float16"), c.count("empty_cache"))
# 추가 수정 (직접 적용함): datasets/colmap.py 를 gsplat 최신본으로 교체 후
#  - test_every<=0 이면 전부 학습용, alpha_mask 로딩 추가, already_undistorted 이면 왜곡 보정 생략
#  - 트레이너 fix()에서 parser.already_undistorted = True
