"""Build unsigned source installer ZIP and Debian package from an explicit allowlist."""
from pathlib import Path
import shutil, subprocess, tempfile, zipfile, hashlib
ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/"dist"
VERSION="0.2.0"
FILES=["app.py","hardware.py","README.md","LICENSE","requirements.txt","web/index.html","web/app.css","web/app.js","web/hwinfo.js"]
def main():
    OUT.mkdir(exist_ok=True)
    z=OUT/f"Nordl-PC-Control-Center-{VERSION}-Windows.zip"
    with zipfile.ZipFile(z,"w",zipfile.ZIP_DEFLATED) as a:
        for f in FILES+["packaging/install_windows.py"]: a.write(ROOT/f,f)
        a.write(ROOT/"packaging/Install-Windows.cmd","Install-Windows.cmd")
    deb=OUT/f"nordl-pc-control-center_{VERSION}_all.deb"
    with tempfile.TemporaryDirectory() as temp:
        base=Path(temp)/"pkg"
        app=base/"usr/share/nordl-pc-control-center"
        for f in FILES:
            d=app/f;d.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/f,d)
        control=base/"DEBIAN";control.mkdir()
        (control/"control").write_text(f"Package: nordl-pc-control-center\nVersion: {VERSION}\nArchitecture: all\nMaintainer: Nordl project\nDepends: python3 (>= 3.10), python3-psutil\nSection: utils\nPriority: optional\nDescription: Local read-only PC system monitoring dashboard\n")
        bin=base/"usr/bin";bin.mkdir(parents=True)
        launcher=bin/"nordl-pc-control-center"
        launcher.write_text('#!/bin/sh\nexec /usr/bin/python3 /usr/share/nordl-pc-control-center/app.py "$@"\n');launcher.chmod(0o755)
        subprocess.run(["dpkg-deb","--root-owner-group","--build",str(base),str(deb)],check=True)
    (OUT/"SHA256SUMS.txt").write_text("".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in (z,deb)))
if __name__=="__main__":main()
