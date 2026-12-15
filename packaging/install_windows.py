"""Explicit per-user installer; never overwrite a previous installation."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import venv

def main():
    if sys.platform != "win32" or sys.version_info < (3,10):
        raise SystemExit("Windows and Python 3.10+ required.")
    src=Path(__file__).resolve().parent.parent
    target=Path(os.environ["LOCALAPPDATA"])/"Nordl-PC-Control-Center-Public"/"1.0.0-rc.1"
    if target.exists():
        raise SystemExit(f"Already exists: {target}. No files changed; use its launcher or choose a fresh installation.")
    print(f"Install to {target}? This installs psutil from PyPI, requires internet, and creates no service.")
    if input("Type INSTALL to continue: ")!="INSTALL":
        return
    target.mkdir(parents=True,exist_ok=False)
    for f in ("app.py","hardware.py","windows_gpu.py","README.md","LICENSE","requirements.txt","RELEASE-ACCEPTANCE.md"):
        shutil.copy2(src/f,target/f)
    shutil.copytree(src/"web",target/"web")
    venv.EnvBuilder(with_pip=True).create(target/".venv")
    python=target/".venv/Scripts/python.exe"
    subprocess.run([str(python),"-m","pip","install","-r",str(target/"requirements.txt")],check=True)
    subprocess.run([str(python),str(target/"app.py"),"--check"],check=True)
    (target/"Start-Nordl.cmd").write_text('@echo off\ncd /d "%~dp0"\n".venv\\Scripts\\python.exe" app.py --open\npause\n',encoding="ascii")
    print(f"Installed. Open {target/'Start-Nordl.cmd'} to start. No auto-start.")
if __name__=="__main__":
    main()
