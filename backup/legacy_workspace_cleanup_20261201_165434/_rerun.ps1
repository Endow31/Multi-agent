$ErrorActionPreference = "Stop"
$env:PYTHONIOENCODING = "utf-8"
$steps = @(
  "sim\exp_v5_grid.py",
  "sim\exp_v5_dx.py",
  "sim\exp_v5_insertion.py",
  "sim\exp_v5_roll.py",
  "sim\exp_v5_bottleneck.py"
)
foreach ($s in $steps) {
  $t0 = Get-Date
  "=== START $s $(Get-Date -Format o)" | Out-File -FilePath "sim\results\_v5_rerun.log" -Append -Encoding utf8
  python -X utf8 $s *>> "sim\results\_v5_rerun.log"
  if ($LASTEXITCODE -ne 0) { "FAILED $s exit=$LASTEXITCODE" | Out-File -FilePath "sim\results\_v5_rerun.log" -Append -Encoding utf8; exit 1 }
  $env:V5_KAPPA = "1"
  "=== START sim\exp_v5_closed_loop.py kappa=1 $(Get-Date -Format o)" | Out-File -FilePath "sim\results\_v5_rerun.log" -Append -Encoding utf8
  python -X utf8 sim\exp_v5_closed_loop.py *>> "sim\results\_v5_rerun.log"
  if ($LASTEXITCODE -ne 0) { "FAILED closed_loop k1" | Out-File -FilePath "sim\results\_v5_rerun.log" -Append -Encoding utf8; exit 1 }
  break
}
"=== START closed_loop kappa=0" | Out-File -FilePath "sim\results\_v5_rerun.log" -Append -Encoding utf8
$env:V5_KAPPA = "0"
python -X utf8 sim\exp_v5_closed_loop.py *>> "sim\results\_v5_rerun.log"
if ($LASTEXITCODE -ne 0) { "FAILED closed_loop k0" | Out-File -FilePath "sim\results\_v5_rerun.log" -Append -Encoding utf8; exit 1 }
Remove-Item Env:V5_KAPPA
"=== START nopose_diag" | Out-File -FilePath "sim\results\_v5_rerun.log" -Append -Encoding utf8
python -X utf8 sim\exp_v5_nopose_diag.py *>> "sim\results\_v5_rerun.log"
if ($LASTEXITCODE -ne 0) { "FAILED nopose_diag" | Out-File -FilePath "sim\results\_v5_rerun.log" -Append -Encoding utf8; exit 1 }
"=== START summary" | Out-File -FilePath "sim\results\_v5_rerun.log" -Append -Encoding utf8
python -X utf8 sim\exp_v5_summary.py *>> "sim\results\_v5_rerun.log"
if ($LASTEXITCODE -ne 0) { "FAILED summary" | Out-File -FilePath "sim\results\_v5_rerun.log" -Append -Encoding utf8; exit 1 }
"=== DONE $(Get-Date -Format o)" | Out-File -FilePath "sim\results\_v5_rerun.log" -Append -Encoding utf8