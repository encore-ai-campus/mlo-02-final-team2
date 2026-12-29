# lingbot_ba2.ps1 과 같지만, 대칭 때문에 잘못 이어진 쌍을 지운 DB(restroom_s2) 사용. 3·4번 포인트가 덜 맞는 원인 확인용
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..\..\..')).Path
$db = "$repo\3dgs\data\restroom_s2\database.db"; $c = if ($env:COLMAP_EXE) { $env:COLMAP_EXE } else { 'D:\tools\colmap\bin\colmap.exe' }; $r = "$repo\3dgs\data"; $s = "$r\restroom_lingbot_ba"; $img = "$r\restroom\images"; $log = "$s\ba_pruned.log"
$t0 = Get-Date; Copy-Item $db "$s\database_pruned.db" -Force
function Run($a) { cmd /c "$c $a >> $log 2>&1"; if ($LASTEXITCODE) { throw "$a -> $LASTEXITCODE" } }
Set-Content "$s\drop.txt" 'point3-top-move_00000.jpg' -Encoding ascii
New-Item -ItemType Directory -Force "$s\p_del", "$s\p_reg" | Out-Null
Run "image_deleter --input_path $s\ba2 --output_path $s\p_del --image_names_path $s\drop.txt"
Run "image_registrator --database_path $s\database_pruned.db --input_path $s\p_del --output_path $s\p_reg"
$in = "$s\p_reg"
foreach ($i in 3..6) {
  New-Item -ItemType Directory -Force "$s\p_tri$i", "$s\p_ba$i" | Out-Null
  Run "point_triangulator --database_path $s\database_pruned.db --image_path $img --input_path $in --output_path $s\p_tri$i --clear_points 1 --Mapper.ba_refine_focal_length 0 --Mapper.ba_refine_extra_params 0"
  Run "bundle_adjuster --input_path $s\p_tri$i --output_path $s\p_ba$i --BundleAdjustment.refine_principal_point 0 --BundleAdjustmentCeres.max_num_iterations 100"
  $in = "$s\p_ba$i"
}
New-Item -ItemType Directory -Force "$s\pruned\sparse\0" | Out-Null
Run "point_filtering --input_path $in --output_path $s\pruned\sparse\0"
"BA2_SEC $([int]((Get-Date) - $t0).TotalSeconds)"
