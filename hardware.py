"""Optional local, read-only provider adapters. Missing readings stay unknown."""
import csv
import io
import json
import math
import os
from pathlib import Path
import platform
import re
import subprocess
import windows_gpu
from datetime import datetime, timezone

def number(value, low=0, high=1e15):
    try:
        n = float(value)
        return n if math.isfinite(n) and low <= n <= high else None
    except (ValueError, TypeError):
        return None

def read(path):
    try:
        return path.read_text()[:256].strip()
    except (OSError, UnicodeError):
        return None

def run(exe, args, timeout=5, smart=False):
    if not exe or not Path(exe).is_file():
        return None
    try:
        r = subprocess.run([str(exe), *args], capture_output=True, timeout=timeout,
                           encoding="utf-8", errors="replace", shell=False,
                           stdin=subprocess.DEVNULL,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        valid = r.returncode == 0 or (smart and 0 < r.returncode <= 255 and not (r.returncode & 7))
        return r.stdout if valid and len(r.stdout) <= 250000 else None
    except (OSError, subprocess.TimeoutExpired):
        return None

def powershell(script):
    exe = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    raw = run(exe, ["-NoProfile", "-NonInteractive", "-Command",
                    "[Console]::OutputEncoding=[Text.UTF8Encoding]::new(); $ErrorActionPreference='Stop'; " + script], 8)
    try:
        obj = json.loads(raw or "null")
        return obj if isinstance(obj, list) else [obj] if isinstance(obj, dict) else []
    except ValueError:
        return []

def nvidia_rows(raw):
    out = []
    for r in csv.reader(io.StringIO(raw or ""), skipinitialspace=True):
        if len(r) != 6 or not r[0].strip().isdigit():
            continue
        used, total = number(r[3]), number(r[4])
        out.append(dict(name=r[1].strip()[:120], id="NVIDIA "+r[0].strip(),
                        utilization=number(r[2], 0, 100),
                        vramUsed=used*1048576 if used is not None else None,
                        vramTotal=total*1048576 if total is not None else None,
                        temperature=number(r[5], -40, 200), source="nvidia-smi"))
    return out[:16]

def windows_rows(adapters, counters):
    # WDDM names contain a LUID and physical node. Group process readings by
    # individual engine; the busiest reported engine is not a sum across engines.
    grouped={}
    for r in counters:
        if not isinstance(r,dict):continue
        m=re.search(r"luid_0x([0-9a-f]+)_0x([0-9a-f]+)_phys_(\d+)",str(r.get("Name","")),re.I)
        if not m:continue
        key=(int(m[1],16),int(m[2],16),int(m[3]))
        g=grouped.setdefault(key,{"engines":{},"used":None})
        v=number(r.get("DedicatedUsage"))
        if v is not None: g["used"]=v
        e=re.search(r"_eng_(\d+)_engtype_",str(r.get("Name","")),re.I)
        u=number(r.get("UtilizationPercentage"),0,100)
        if e and u is not None:g["engines"][e[1]]=g["engines"].get(e[1],0)+u
    for key in adapters:
        if not any(k[:2]==key for k in grouped): grouped[(*key,0)]={"engines":{},"used":None}
    out=[]
    for key,g in sorted(grouped.items())[:16]:
        a=adapters.get(key[:2],{})
        # Multi-node totals are not partitioned; only single-node capacity is shown.
        total=a.get("vramTotal") if sum(k[:2]==key[:2] for k in grouped)==1 else None
        out.append(dict(id=f"wddm-{key[0]:08x}-{key[1]:08x}-{key[2]}",name=a.get("name") or "Windows GPU adapter",
            utilization=min(100,max(g["engines"].values())) if g["engines"] else None,
            vramUsed=g["used"],vramTotal=total,temperature=None,power=None,
            source="Windows DXGI / WDDM counters",utilizationKind="Busiest reported engine"))
    return out

def hwmon_temp(device):
    readings=[]
    for h in sorted((device/"hwmon").glob("hwmon*"))[:8]:
        for p in sorted(h.glob("temp*_input"))[:16]:
            n=number(read(p),-40000,200000)
            if n is not None:readings.append(n/1000)
    return max(readings) if readings else None

def gpu():
    sys = platform.system()
    candidates = [Path("/usr/bin/nvidia-smi")] if sys == "Linux" else [
        Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32/nvidia-smi.exe",
        Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "NVIDIA Corporation/NVSMI/nvidia-smi.exe"] if sys == "Windows" else []
    exe = next((p for p in candidates if p.is_file()), None)
    rows = nvidia_rows(run(exe, ["--query-gpu=index,name,utilization.gpu,memory.used,memory.total,temperature.gpu", "--format=csv,noheader,nounits"]))
    if sys == "Linux":
        for p in sorted(Path("/sys/class/drm").glob("card*"))[:64]:
            if not re.fullmatch(r"card\d+", p.name) or read(p/"device/vendor") not in ("0x1002","0x8086"):
                continue
            d=p/"device"
            vendor=read(d/"vendor")
            rows.append(dict(name=("AMD" if vendor=="0x1002" else "Intel")+" GPU ("+p.name+")", id=p.name,
                             utilization=number(read(d/"gpu_busy_percent"),0,100),
                             vramUsed=number(read(d/"mem_info_vram_used")),
                             vramTotal=number(read(d/"mem_info_vram_total")),
                             temperature=hwmon_temp(d), source="Linux DRM sysfs"))
    if sys == "Windows":
        # Native vendor-neutral adapter inventory; WDDM counters optional.
        # Use WDDM/DXGI instead of combining uncorrelated NVIDIA indexes.
        native=windows_gpu.adapters()
        counters=powershell("""
          $m=@(); $e=@()
          try {$m=@(Get-CimInstance -ClassName Win32_PerfFormattedData_GPUPerformanceCounters_GPUAdapterMemory -OperationTimeoutSec 3 | Select-Object -First 64 Name,DedicatedUsage)} catch {}
          try {$e=@(Get-CimInstance -ClassName Win32_PerfFormattedData_GPUPerformanceCounters_GPUEngine -OperationTimeoutSec 3 | Select-Object -First 2048 Name,UtilizationPercentage)} catch {}
          @($m+$e) | ConvertTo-Json -Compress
        """)
        w=windows_rows(native,counters)
        if w: rows=w
    return result(rows[:16], "GPU readings depend on drivers. Windows utilization is the busiest reported engine, not a sum of engines. Unavailable counters remain unknown.")

def result(rows,note):
    return {"timestamp":datetime.now(timezone.utc).isoformat(),"state":"available" if rows else "unavailable","devices":rows,"note":note}

def nvme_smart(raw):
    try:
        obj=json.loads(raw or "null")
        if not isinstance(obj,dict): return {}
        status=obj.get("smart_status") or {}
        passed=status.get("passed")
        temp=obj.get("temperature") or {}
        log=obj.get("nvme_smart_health_information_log") or {}
        return {"health": "Passed" if passed is True else "Failed" if passed is False else None,
                "temperature": number(temp.get("current"),-40,200),
                "wear": number(log.get("percentage_used"),0,255)}
    except (ValueError,AttributeError,TypeError):
        return {}

def storage():
    rows=[]
    sys=platform.system()
    if sys=="Windows":
        script = """Get-PhysicalDisk | Select-Object -First 12 | ForEach-Object {
          $d=$_; $r=$null; try { $r=Get-StorageReliabilityCounter -PhysicalDisk $d -ErrorAction Stop } catch {}
          [pscustomobject]@{Name=$d.FriendlyName; Media=[string]$d.MediaType; Health=[string]$d.HealthStatus; Temperature=$r.Temperature; Wear=$r.Wear}
        } | ConvertTo-Json -Compress"""
        for r in powershell(script):
            if not isinstance(r,dict): continue
            rows.append(dict(name=str(r.get("Name") or "Physical disk")[:120],
                             health=str(r.get("Health") or "Unknown")[:40],
                             temperature=number(r.get("Temperature"),1,150),
                             wear=number(r.get("Wear"),0,100),source="Windows Storage Management"))
    elif sys=="Linux":
        smart=next((x for x in (Path("/usr/sbin/smartctl"),Path("/usr/bin/smartctl")) if x.is_file()),None)
        checked=0
        for p in sorted(Path("/sys/class/nvme").glob("nvme*"))[:16]:
            if not re.fullmatch(r"nvme\d+",p.name): continue
            temps=[]
            for h in sorted((p/"device/hwmon").glob("hwmon*"))[:8]:
                for t in sorted(h.glob("temp*_input"))[:16]:
                    n=number(read(t),-40000,200000)
                    if n is not None: temps.append(n/1000)
            d={}
            if smart and checked<2 and Path("/dev",p.name).exists():
                checked+=1
                d=nvme_smart(run(smart,["-j","-H","-A","/dev/"+p.name],timeout=3,smart=True))
            reported=d.get("temperature")
            rows.append(dict(name=p.name+" "+(read(p/"model") or "NVMe")[:100],
                             health=d.get("health"),temperature=reported if reported is not None else max(temps) if temps else None,
                             wear=d.get("wear"),source="Linux NVMe sysfs + smartctl" if any(v is not None for v in d.values()) else "Linux NVMe sysfs (temperature only)"))
        for p in sorted(Path("/sys/block").glob("sd*"))[:32]:
            if not re.fullmatch(r"sd[a-z]+",p.name) or read(p/"removable")!="0":continue
            # Skip USB and other non-ATA devices. Do not scan or wake disks.
            try:
                if not re.search(r"/ata\d+/",str(p.resolve())):continue
            except OSError:continue
            d={}
            if smart and checked<2 and Path("/dev",p.name).exists():
                checked+=1
                d=nvme_smart(run(smart,["-j","-n","standby","-H","-A","/dev/"+p.name],timeout=3,smart=True))
            rows.append(dict(name=p.name+" "+(read(p/"device/model") or "ATA disk")[:100],
                health=d.get("health"),temperature=d.get("temperature"),wear=None,source="Linux ATA SMART (non-waking, if accessible)"))
    return result(rows, "Physical disks are not mapped to drive letters. Linux SMART requires existing smartctl and device access; at most two drives are queried without elevation. ATA wear is not inferred. Unknown is not healthy.")
