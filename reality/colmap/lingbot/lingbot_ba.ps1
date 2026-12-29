# LingBot 포즈를 시작값으로, 기존 COLMAP 매칭(대칭 쌍을 지우지 않은 원본 DB 사본)으로 점 만들기 + 전체 보정 2회
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..\..\..')).Path
$ErrorActionPreference = 'Continue'
$c = if ($env:COLMAP_EXE) { $env:COLMAP_EXE } else { 'D:\tools\colmap\bin\colmap.exe' }; $r = "$repo\3dgs\data"; $s = "$r\restroom_lingbot_ba"; $img = "$r\restroom\images"
Copy-Item "$r\restroom\database.db" "$s\database.db" -Force
$t0 = Get-Date; $in = "$s\init"
foreach ($i in 1, 2) {
  New-Item -ItemType Directory -Force "$s\tri$i", "$s\ba$i" | Out-Null
  # 첫 회는 포즈가 cm 단위로 어긋나므로 허용 오차를 넉넉히, 2회는 기본값
  $e = if ($i -eq 1) { '12' } else { '4' }
  cmd /c "$c point_triangulator --database_path $s\database.db --image_path $img --input_path $in --output_path $s\tri$i --clear_points 1 --Mapper.ba_refine_focal_length 0 --Mapper.ba_refine_extra_params 0 --Mapper.tri_merge_max_reproj_error $e --Mapper.tri_complete_max_reproj_error $e --Mapper.filter_max_reproj_error $e --Mapper.tri_create_max_angle_error $(if ($i -eq 1) {'4'} else {'2'}) --Mapper.tri_continue_max_angle_error $(if ($i -eq 1) {'4'} else {'2'}) >> $s\ba.log 2>&1"
  if ($LASTEXITCODE) { throw "tri$i $LASTEXITCODE" }
  cmd /c "$c bundle_adjuster --input_path $s\tri$i --output_path $s\ba$i --BundleAdjustment.refine_principal_point 0 --BundleAdjustmentCeres.max_num_iterations 100 >> $s\ba.log 2>&1"
  if ($LASTEXITCODE) { throw "ba$i $LASTEXITCODE" }
  cmd /c "$c model_analyzer --path $s\tri$i 2>&1" | Select-String 'Registered images|Points:|track length|reprojection'
  cmd /c "$c model_analyzer --path $s\ba$i 2>&1" | Select-String 'Registered images|Points:|track length|reprojection'
  $in = "$s\ba$i"
}
"BA_SEC $([int]((Get-Date) - $t0).TotalSeconds)"
