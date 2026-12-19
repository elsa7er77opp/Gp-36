# GP36 disk report - READ ONLY. It only measures sizes and writes one text file. Nothing is deleted.
$out = "C:\Users\ahmed\Desktop\GP36_AI\review\disk_report_2026-12-18.txt"
$H = "C:\Users\ahmed"
function SizeGB($p) {
  $sum = 0
  try { foreach ($f in [System.IO.Directory]::EnumerateFiles($p, "*", [System.IO.SearchOption]::AllDirectories)) { try { $sum += ([System.IO.FileInfo]$f).Length } catch {} } } catch {
    $sum = (Get-ChildItem -LiteralPath $p -Recurse -Force -File -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum }
  return [math]::Round($sum/1GB, 2)
}
function Level1($root) {
  "`r`n=== $root (GB, largest first) ===" | Out-File $out -Append -Encoding utf8
  $rows = @()
  Get-ChildItem -LiteralPath $root -Force -Directory -ErrorAction SilentlyContinue | Where-Object { -not ($_.Attributes -band [IO.FileAttributes]::ReparsePoint) } | ForEach-Object {
    Write-Host "measuring $($_.FullName)"
    $rows += [pscustomobject]@{ GB = (SizeGB $_.FullName); Path = $_.FullName } }
  $rows | Sort-Object GB -Descending | Select-Object -First 25 | ForEach-Object { "{0,8}  {1}" -f $_.GB, $_.Path } | Out-File $out -Append -Encoding utf8
}
"GP36 disk report  $(Get-Date)" | Out-File $out -Encoding utf8
Get-PSDrive -PSProvider FileSystem | ForEach-Object { "{0}: used {1:N1} GB  free {2:N1} GB" -f $_.Name, ($_.Used/1GB), ($_.Free/1GB) } | Out-File $out -Append -Encoding utf8
foreach ($r in @("C:\", $H, "$H\AppData\Local", "$H\AppData\Roaming", "$H\Desktop", "$H\Desktop\GP36_AI", "$H\Downloads", "$H\Documents")) { if (Test-Path $r) { Level1 $r } }
"`r`n=== Files bigger than 1 GB on C: ===" | Out-File $out -Append -Encoding utf8
Get-ChildItem C:\ -Recurse -Force -File -ErrorAction SilentlyContinue | Where-Object { $_.Length -gt 1GB } | Sort-Object Length -Descending | Select-Object -First 60 | ForEach-Object { "{0,8:N2}  {1}  {2:yyyy-MM-dd}" -f ($_.Length/1GB), $_.FullName, $_.LastWriteTime } | Out-File $out -Append -Encoding utf8
"`r`nDONE $(Get-Date)" | Out-File $out -Append -Encoding utf8
Write-Host "DONE - report saved to $out"
