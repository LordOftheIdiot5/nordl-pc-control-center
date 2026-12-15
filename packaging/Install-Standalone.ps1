$ErrorActionPreference='Stop'
$target=Join-Path $env:LOCALAPPDATA 'Nordl-PC-Control-Center-Standalone\1.0.0-rc.1'
if(Test-Path -LiteralPath $target){throw 'This version already exists; no files changed.'}
Write-Host "Install to $target? No service or automatic startup is created."
if((Read-Host 'Type INSTALL to confirm') -ne 'INSTALL'){exit}
New-Item -ItemType Directory -Path $target -ErrorAction Stop | Out-Null
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'Nordl-PC-Control-Center.exe'),(Join-Path $PSScriptRoot '_internal'),(Join-Path $PSScriptRoot 'LICENSE'),(Join-Path $PSScriptRoot 'README.md'),(Join-Path $PSScriptRoot 'Start-Nordl.cmd') -Destination $target -Recurse
$exe=Join-Path $target 'Nordl-PC-Control-Center.exe'
& $exe --check
if($LASTEXITCODE){throw 'Installed executable self-check failed; no shortcut created.'}
$desktop=[Environment]::GetFolderPath('Desktop')
$link=Join-Path $desktop 'Nordl PC Control Center RC.lnk'
if(-not (Test-Path -LiteralPath $link)){
  $s=(New-Object -ComObject WScript.Shell).CreateShortcut($link)
  $s.TargetPath=Join-Path $target 'Start-Nordl.cmd'
  $s.WorkingDirectory=$target
  $s.Save()
}
Write-Host "Installed. Open the desktop shortcut or Start-Nordl.cmd. To uninstall close the dashboard, remove its version folder and matching shortcut manually."
