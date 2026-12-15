param([switch]$AcceptUninstall)
$ErrorActionPreference='Stop'
$target=Join-Path $env:LOCALAPPDATA 'Nordl-PC-Control-Center-Standalone\1.0.0'
if(-not (Test-Path -LiteralPath $target -PathType Container)){throw 'No matching installation.'}
$item=Get-Item -LiteralPath $target
if($item.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Refusing to remove a reparse point.'}
$parent=Get-Item -LiteralPath (Split-Path -Parent $target)
if($parent.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Refusing to remove a redirected parent.'}
$marker=Join-Path $target '.nordl-public-install'
if(-not (Test-Path -LiteralPath $marker -PathType Leaf) -or (Get-Content -LiteralPath $marker -Raw).Trim() -ne 'Nordl-PC-Control-Center-Standalone:1.0.0'){throw 'Install marker absent or invalid.'}
if(-not $AcceptUninstall -and (Read-Host 'Close this dashboard. Type UNINSTALL to remove ONLY this version') -ne 'UNINSTALL'){exit}
# Do not stop any process. Reject an executable that is still running or any
# junction/symlink under the installation before attempting removal.
$exe=Join-Path $target 'Nordl-PC-Control-Center.exe'
if(Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq $exe }){throw 'This dashboard is running. Close it first.'}
if(Get-ChildItem -LiteralPath $target -Force -Recurse -Attributes ReparsePoint){throw 'Refusing to remove an installation containing links.'}
$desktop=[Environment]::GetFolderPath('Desktop')
$link=Join-Path $desktop 'Nordl PC Control Center.lnk'
if(Test-Path -LiteralPath $link -PathType Leaf){
  $s=(New-Object -ComObject WScript.Shell).CreateShortcut($link)
  if($s.TargetPath -eq (Join-Path $target 'Start-Nordl.cmd')){Remove-Item -LiteralPath $link -Force}
}
Set-Location -LiteralPath $env:TEMP
Remove-Item -LiteralPath $target -Recurse -Force
Write-Host 'Removed this public version only; no other installation, service or process was stopped.'
