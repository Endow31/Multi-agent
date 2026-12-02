$ErrorActionPreference = "Stop"
$log = "sim\results\_v5_rerun2.log"
$steps = @("sim\exp_v5_dx.py", "sim\exp_v5_insertion.py", "sim\exp_v5_roll.py", "sim\exp_v5_bottleneck.py")
foreach ($s in $steps) {
  "=== START $s $(Get-Date -Format o)" | Out-File -FilePath $log -Append -Encoding utf8
  python -X utf8 $s 2>&1 | Out-File -FilePath $log -Append -Encoding utf8
  if ($LASTEXITCODE -ne 0) { "FAILED $s" | Out-File -FilePath $log -Append -Encoding utf8; exit 1 }
}
"=== START closed_loop kappa=0" | Out-File -FilePath $log -Append -Encoding utf8
$env:V5_KAPPA = "0"
python -X utf8 sim\exp_v5_closed_loop.py 2>&1 | Out-File -FilePath $log -Append -Encoding utf8
if ($LASTEXITCODE -ne 0) { "FAILED k0" | Out-File -FilePath $log -Append -Encoding utf8; exit 1 }
Remove-Item Env:V5_KAPPA
"=== START nopose_diag" | Out-File -FilePath $log -Append -Encoding utf8
python -X utf8 sim\exp_v5_nopose_diag.py 2>&1 | Out-File -FilePath $log -Append -Encoding utf8
if ($LASTEXITCODE -ne 0) { "FAILED e57" | Out-File -FilePath $log -Append -Encoding utf8; exit 1 }
"=== START summary" | Out-File -FilePath $log -Append -Encoding utf8
python -X utf8 sim\exp_v5_summary.py 2>&1 | Out-File -FilePath $log -Append -Encoding utf8
if ($LASTEXITCODE -ne 0) { "FAILED summary" | Out-File -FilePath $log -Append -Encoding utf8; exit 1 }
"=== DONE $(Get-Date -Format o)" | Out-File -FilePath $log -Append -Encoding utf8