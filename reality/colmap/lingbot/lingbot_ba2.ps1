# lingbot_ba.ps1 다음 단계: 튄 사진 1장(point3-top-move_00000)을 빼고 다시 등록 → 점 만들기·전체 보정 반복
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..\..\..')).Path
$c = if ($env:COLMAP_EXE) { $env:COLMAP_EXE } else { 'D:\tools\colmap\bin\colmap.exe' }; $r = "$repo\3dgs\data"; $s = "$r\restroom_lingbot_ba"; $img = "$r\restroom\images"; $log = "$s\ba_stage2.log"
$t0 = Get-Date
function Run($a) { cmd /c "$c $a >> $log 2>&1"; if ($LASTEXITCODE) { throw "$a -> $LASTEXITCODE" } }
Set-Content "$s\drop.txt" 'point3-top-move_00000.jpg' -Encoding ascii
New-Item -ItemType Directory -Force "$s\del", "$s\reg" | Out-Null
Run "image_deleter --input_path $s\ba2 --output_path $s\del --image_names_path $s\drop.txt"
Run "image_registrator --database_path $s\database.db --input_path $s\del --output_path $s\reg"
$in = "$s\reg"
foreach ($i in 3..6) {
  New-Item -ItemType Directory -Force "$s\tri$i", "$s\ba$i" | Out-Null
  Run "point_triangulator --database_path $s\database.db --image_path $img --input_path $in --output_path $s\tri$i --clear_points 1 --Mapper.ba_refine_focal_length 0 --Mapper.ba_refine_extra_params 0"
  Run "bundle_adjuster --input_path $s\tri$i --output_path $s\ba$i --BundleAdjustment.refine_principal_point 0 --BundleAdjustmentCeres.max_num_iterations 100"
  $in = "$s\ba$i"
}
New-Item -ItemType Directory -Force "$s\sparse\0" | Out-Null
Run "point_filtering --input_path $in --output_path $s\sparse\0"
"BA2_SEC $([int]((Get-Date) - $t0).TotalSeconds)"
