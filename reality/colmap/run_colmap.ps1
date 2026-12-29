# 윈도우 COLMAP 4.2.1(GPU)로 카메라 위치 계산
# 사용: powershell -File run_colmap.ps1 -Scene 3dgs\data\restroom
param([string]$Scene, [string]$Mapper = 'mapper')
$ErrorActionPreference = 'Continue'
$c = if ($env:COLMAP_EXE) { $env:COLMAP_EXE } else { 'D:\tools\colmap\bin\colmap.exe' }
$db = "$Scene\database.db"
$log = "$Scene\colmap.log"
New-Item -ItemType Directory -Force "$Scene\sparse" | Out-Null
function Step($name, [string[]]$a) {
  $t = Get-Date
  "=== $name $(Get-Date -Format HH:mm:ss)" | Tee-Object -FilePath $log -Append
  $argLine = ($a | ForEach-Object { if ($_ -match '\s') { "`"$_`"" } else { $_ } }) -join ' '
  cmd /c "$c $argLine >> `"$log`" 2>&1"
  if ($LASTEXITCODE -ne 0) { throw "$name failed ($LASTEXITCODE)" }
  "=== $name done in $([int]((Get-Date) - $t).TotalSeconds)s" | Tee-Object -FilePath $log -Append
}
# 광각 렌즈 왜곡을 고려해 OPENCV 모델, 같은 폰 카메라이므로 카메라 1대로 공유
Step 'feature_extractor' @('feature_extractor', '--database_path', $db, '--image_path', "$Scene\images",
  '--ImageReader.camera_model', 'OPENCV', '--ImageReader.single_camera', '1',
  '--FeatureExtraction.use_gpu', '1')
# 영상 여러 개가 섞여 있어 영상 간 연결을 위해 전부-대-전부 매칭
Step 'exhaustive_matcher' @('exhaustive_matcher', '--database_path', $db,
  '--FeatureMatching.use_gpu', '1', '--FeatureMatching.guided_matching', '1')
Step $Mapper @($Mapper, '--database_path', $db, '--image_path', "$Scene\images", '--output_path', "$Scene\sparse")
Get-ChildItem "$Scene\sparse" | ForEach-Object {
  "--- model $($_.Name)" | Tee-Object -FilePath $log -Append
  cmd /c "$c model_analyzer --path `"$($_.FullName)`" >> `"$log`" 2>&1"
}
