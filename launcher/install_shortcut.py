"""Create a single current-user Windows desktop shortcut; no admin rights."""
import os, subprocess, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
if os.name!='nt':sys.exit('Run INSTALL_FIN360.bat on Windows.')
if not (HERE/'OPEN_FIN360.bat').is_file():sys.exit('Missing OPEN_FIN360.bat')
# Pass paths in environment to avoid interpolating user-controlled text into PowerShell.
env=os.environ.copy();env['FIN360_LAUNCHER_HOME']=str(HERE)
ps=r'''
$ErrorActionPreference='Stop'
$desktop=[Environment]::GetFolderPath('DesktopDirectory')
if ([string]::IsNullOrWhiteSpace($desktop) -or -not (Test-Path -LiteralPath $desktop)) { throw 'Desktop folder not found.' }
$dir=$env:FIN360_LAUNCHER_HOME
$link=Join-Path $desktop 'FIN360 AI.lnk'
$ws=New-Object -ComObject WScript.Shell
$s=$ws.CreateShortcut($link)
$s.TargetPath=$env:ComSpec
$s.Arguments='/d /c ""'+(Join-Path $dir 'OPEN_FIN360.bat')+'""'
$s.WorkingDirectory=$dir
$s.WindowStyle=1
$s.Description='FIN360 AI - Financial and credit intelligence desktop launcher'
$s.IconLocation=(Join-Path $dir 'FIN360.ico')+',0'
$s.Save()
Write-Output ('Shortcut created: '+$link)
'''
result=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',ps],env=env)
sys.exit(result.returncode)
