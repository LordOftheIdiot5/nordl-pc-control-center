"""Nordl PC Control Center public preview. All data remains on loopback."""
from __future__ import annotations

import argparse
from collections import deque
import ctypes
from datetime import datetime, timezone
import json
import os
import platform
from pathlib import Path
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
import webbrowser

import psutil
import hardware

VERSION = "1.0.0-rc.1"
WEB = Path(__file__).resolve().parent / "web"
GIB = 1024**3
LOCAL_FS = {"ext2", "ext3", "ext4", "btrfs", "xfs", "f2fs", "zfs", "bcachefs",
            "ntfs", "ntfs3", "exfat", "vfat", "fat32", "apfs", "hfs", "hfsplus",
            "ufs", "overlay", "aufs", "reiserfs", "refs"}
ASSETS = {"/": ("index.html", "text/html; charset=utf-8"),
          "/app.css": ("app.css", "text/css; charset=utf-8"),
          "/app.js": ("app.js", "text/javascript; charset=utf-8"),
          "/hwinfo.js": ("hwinfo.js", "text/javascript; charset=utf-8")}


def stamp():
    return datetime.now(timezone.utc).isoformat()


def percent(value, total):
    return round(100 * value / total, 1) if total > 0 else None


def local_partitions():
    """Only known local filesystems; no network shares, mounts or scans."""
    seen = set()
    result = []
    system = platform.system()
    for disk in psutil.disk_partitions(all=False):
        path, fs = disk.mountpoint, disk.fstype.lower()
        if path in seen or fs not in LOCAL_FS:
            continue
        if system == "Windows":
            try:
                if ctypes.windll.kernel32.GetDriveTypeW(str(path)) != 3:
                    continue
            except (AttributeError, OSError):
                continue
        # On Unix only known local filesystems and local device/root.
        elif not (disk.device.startswith("/dev/") or path == "/" or fs in {"zfs", "btrfs"}):
            continue
        seen.add(path)
        try:
            u = psutil.disk_usage(path)
            if u.total <= 0:
                continue
            result.append({"mount": path, "filesystem": fs, "total": u.total,
                           "free": u.free, "usedPercent": u.percent})
        except (OSError, PermissionError):
            continue
        if len(result) == 20:
            break
    # Containers can omit overlay root in partition enumeration.
    if system == "Linux" and "/" not in seen and len(result) < 20:
        try:
            local_root = next((d for d in psutil.disk_partitions(all=True)
                               if d.mountpoint == "/" and d.fstype.lower() in LOCAL_FS), None)
            if local_root:
                u = psutil.disk_usage("/")
                if u.total <= 0:
                    return result
                result.append({"mount": "/", "filesystem": local_root.fstype,
                               "total": u.total, "free": u.free, "usedPercent": u.percent})
        except (OSError, PermissionError):
            pass
    return result


def inventory():
    return {"timestamp": stamp(), "os": platform.system(), "release": platform.release(),
            "architecture": platform.machine(), "cpu": platform.processor() or None,
            "logicalCores": psutil.cpu_count(), "physicalCores": psutil.cpu_count(logical=False),
            "memoryBytes": psutil.virtual_memory().total, "disks": local_partitions()}


def process_groups():
    """On-demand local names/counts/RSS; no PID, arguments, paths or control."""
    groups = {}
    partial = False
    examined = 0
    deadline = time.monotonic() + 2.5
    try:
        # Check the budget before each provider call; slow individual OS calls
        # can still overrun. Limit total enumeration as well as wall time.
        for p in psutil.process_iter():
            if examined >= 400 or time.monotonic() >= deadline:
                partial = True
                break
            examined += 1
            try:
                with p.oneshot():
                    name = p.name()
                    info = p.memory_info()
            except (psutil.Error, OSError):
                partial = True
                continue
            if not name or info is None:
                partial = True
                continue
            key = str(name)[:100]
            g = groups.setdefault(key, {"name": key, "count": 0, "rssBytes": 0})
            g["count"] += 1
            g["rssBytes"] += max(0, int(info.rss))
    except (psutil.Error, OSError):
        partial = True
    return {"timestamp": stamp(), "partial": partial, "examined": examined,
            "groups": sorted(groups.values(), key=lambda x: x["rssBytes"], reverse=True)[:25],
            "note": "Grouped RSS includes shared memory. Partial results are a bounded sample, not a whole-system ranking."}


def temperatures():
    provider = getattr(psutil, "sensors_temperatures", None)
    result = []
    if provider:
        try:
            for chip, readings in provider().items():
                for r in readings:
                    if r.current is not None and -60 <= r.current <= 200:
                        result.append({"channel": str(chip)[:80] + " / " + str(r.label or "sensor")[:80],
                                       "celsius": float(r.current)})
                        if len(result) >= 64:
                            break
                if len(result) >= 64:
                    break
        except (OSError, psutil.Error, ValueError):
            pass
    return {"timestamp": stamp(), "channels": result,
            "state": "available" if result else "unavailable",
            "note": "Provider-reported channels only; physical device mapping is not assumed."}


def advise(sample, minutes, devices):
    """Evidence-based local review, no guaranteed compatibility or purchase actions."""
    rows = []
    def push(part, level, title, evidence, action):
        rows.append(dict(part=part, level=level, title=title, evidence=evidence, action=action))

    def signal(key, threshold):
        vals = [r[key] for r in minutes if r.get(key) is not None]
        hits = sum(v >= threshold for v in vals)
        return vals, hits, len(vals) >= 10 and hits / len(vals) >= .6

    ram, rh, sustained = signal("ramPercent", 85)
    cpu, ch, cpu_sustained = signal("cpuPercent", 90)
    current_ram = sample.get("ramPercent")
    cap = sample.get("memoryTotal", 0) / GIB
    target = "64 GB" if cap <= 33 else "a higher-capacity matched kit"
    evidence = f"{current_ram:.1f}% RAM occupied; " if current_ram is not None else "RAM unavailable; "
    evidence += f"{rh}/{len(ram)} observed minutes above or equal to 85%."
    if sustained or (current_ram is not None and current_ram >= 90):
        push("Memory", "high" if sustained else "review", "Review RAM capacity", evidence,
             f"If normal workloads remain constrained, consider {target}. Verify compatible memory type, motherboard, CPU and slots. Review software allocation before purchase.")
    else:
        push("Memory", "monitor" if len(ram) >= 10 else "unknown", "No RAM upgrade established", evidence,
             "Collect representative samples while doing normal work.")
    for d in devices:
        free = percent(d["free"], d["total"])
        level = "high" if free < 10 else "review" if free < 20 else "monitor"
        push("Storage " + d["mount"], level, "Review capacity" if free < 20 else "Capacity adequate",
             f'{d["free"]/GIB:.1f} GiB free ({free:.1f}%).',
             "Review growth, backup and safe relocation; verify drive interface and fit before purchase." if free < 20 else "Monitor actual usage; capacity alone does not establish a need to buy.")
    push("Processor", "review" if cpu_sustained else "monitor" if len(cpu) >= 10 else "unknown",
         "Investigate sustained CPU pressure" if cpu_sustained else "No CPU upgrade established",
         f"{ch}/{len(cpu)} observed minutes above or equal to 90%.",
         "Measure representative workloads and rule out memory and thermal limits; verify socket, firmware, cooling and power before buying.")
    push("Graphics", "unknown", "GPU upgrade not established", "Optional GPU readings are not yet included in sustained upgrade advice.",
         "Measure application-specific GPU utilization and performance with a supported provider before buying.")
    rank = {"high": 0, "review": 1, "monitor": 2, "unknown": 3}
    return sorted(rows, key=lambda x: rank[x["level"]])


def gpu_advice(samples):
    # Require measured repeated VRAM pressure on the same provider/device.
    groups={}
    for s in samples:
        for d in s.get("devices",[]):
            t,u=d.get("vramTotal"),d.get("vramUsed")
            if isinstance(t,(int,float)) and t>0 and isinstance(u,(int,float)) and u>=0:
                groups.setdefault((d["id"],d["name"]),[]).append(u/t)
    out=[]
    for (_,name),v in groups.items():
        hits=sum(x>=.9 for x in v)
        if len(v)>=10 and hits/len(v)>=.7:
            out.append({"part":"Graphics: "+name,"level":"review","title":"Review sustained dedicated-memory pressure",
                        "evidence":f"{hits}/{len(v)} optional samples at or above 90% of reported dedicated capacity.",
                        "action":"Check application performance, GPU memory allocation, shared memory and compatible GPU options before buying. Integrated GPU capacity may not represent a replaceable card."})
    return out[:8]


class Monitor:
    """Bounded session-only history, no persistent data or background collector."""
    def __init__(self):
        self.lock = threading.RLock()
        self.last = 0.0
        self.cached = None
        self.history = deque(maxlen=1200)
        self.minutes = deque(maxlen=60)
        self.last_minute = None
        self.inventory_at = -float("inf")
        self.devices = None
        self.process_at = -float("inf")
        self.processes = None
        self.sensor_at = -float("inf")
        self.sensor_data = None
        self.optional = {}
        self.hardware_history = deque(maxlen=120)
        self.io_previous = None

    def get_sample(self):
        with self.lock:
            t = time.monotonic()
            if self.cached is not None and t - self.last < 3:
                return self.cached
            # Small bounded interval yields an actual CPU sample, not a first-call zero.
            cpu = psutil.cpu_percent(interval=.15)
            m = psutil.virtual_memory()
            data = {"timestamp": stamp(), "epoch": int(time.time()), "cpuPercent": cpu,
                    "ramPercent": percent(m.total - m.available, m.total),
                    "memoryTotal": m.total, "memoryAvailable": m.available}
            self.cached, self.last = data, time.monotonic()
            self.history.append(data)
            minute = data["epoch"] // 60
            if minute != self.last_minute:
                self.minutes.append(data)
                self.last_minute = minute
            return data

    def get_inventory(self):
        with self.lock:
            if self.devices is None or time.monotonic() - self.inventory_at >= 60:
                self.devices = inventory()
                self.inventory_at = time.monotonic()
            return self.devices

    def get_processes(self):
        with self.lock:
            if self.processes is None or time.monotonic() - self.process_at >= 30:
                self.processes = process_groups()
                self.process_at = time.monotonic()
            return self.processes

    def get_sensors(self):
        with self.lock:
            if self.sensor_data is None or time.monotonic() - self.sensor_at >= 60:
                self.sensor_data = temperatures()
                self.sensor_at = time.monotonic()
            return self.sensor_data

    def disk_rates(self):
        with self.lock:
            now=time.monotonic()
            try:
                old=self.io_previous
                if old and now-old[0]<3:return old[3]
                c=psutil.disk_io_counters()
                if c is None:return {"timestamp":stamp(),"read":None,"write":None}
                data={"timestamp":stamp(),"read":None,"write":None}
                if old and now-old[0]<=120:
                    dt=now-old[0]
                    for k,v,prev in (("read",c.read_bytes,old[1]),("write",c.write_bytes,old[2])):
                        if v>=prev:data[k]=(v-prev)/dt
                self.io_previous=(now,c.read_bytes,c.write_bytes,data)
                return data
            except (OSError,psutil.Error):
                return {"timestamp":stamp(),"read":None,"write":None}

    def hardware_advice(self):
        with self.lock:
            return gpu_advice(list(self.hardware_history))

    def get_optional(self, name):
        with self.lock:
            at, data = self.optional.get(name, (0, None))
            if data is None or time.monotonic()-at >= (15 if name=="gpu" else 120):
                data = {"gpu": hardware.gpu, "storage": hardware.storage}[name]()
                self.optional[name] = (time.monotonic(), data)
                if name=="gpu":self.hardware_history.append(data)
            return data

    def overview(self):
        sample = self.get_sample()
        devices = self.get_inventory()
        with self.lock:
            now = int(time.time())
            points = [x for x in self.history if now - 7200 <= x["epoch"] <= now]
            minutes = [x for x in self.minutes if now - 3600 <= x["epoch"] <= now]
            return {"version": VERSION, "sample": sample, "inventory": devices,
                    "history": points, "observedMinutes": len(minutes),
                    "advice": advise(sample, minutes, devices["disks"]) + self.hardware_advice()}


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def do_GET(self):
        expected = f"127.0.0.1:{self.server.server_port}"
        if self.headers.get("Host") != expected or self.headers.get("Sec-Fetch-Site") not in (None, "same-origin", "none") or self.headers.get("Origin") not in (None, "http://" + expected):
            self.send_error(403)
            return
        try:
            if self.path in ASSETS:
                file, kind = ASSETS[self.path]
                payload = (WEB / file).read_bytes()
            else:
                m = self.server.monitor
                routes = {"/api/overview": m.overview, "/api/processes": m.get_processes,
                          "/api/sensors": m.get_sensors,
                          "/api/gpu": lambda: m.get_optional("gpu"),
                          "/api/storage-health": lambda: m.get_optional("storage"),
                          "/api/disk-rates": m.disk_rates,
                          "/api/identity": lambda: {"application": "nordl-pc-control-center", "version": VERSION}}
                if self.path not in routes:
                    self.send_error(404)
                    return
                payload = json.dumps(routes[self.path](), allow_nan=False).encode("utf-8")
                kind = "application/json; charset=utf-8"
        except (OSError, psutil.Error, ValueError):
            self.send_error(503, "Provider unavailable")
            return
        self.send_response(200)
        for k,v in {"Content-Type":kind,"Content-Length":str(len(payload)),
                    "Cache-Control":"no-store","X-Content-Type-Options":"nosniff",
                    "X-Frame-Options":"DENY","Referrer-Policy":"no-referrer",
                    "Content-Security-Policy":"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'"}.items():
            self.send_header(k,v)
        self.end_headers()
        try:
            self.wfile.write(payload)
        except (ConnectionError, TimeoutError):
            pass

    def do_POST(self):
        # Drain only a tiny declared body, without parsing it, so Windows
        # does not reset a legitimate rejection with unread inbound bytes.
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if 0 < n <= 512:
                self.connection.settimeout(1)
                self.rfile.read(n)
        except (ValueError, OSError):
            pass
        self.send_error(405)
    def log_message(self, *_):
        pass


def make_server(port=18780):
    http = HTTPServer(("127.0.0.1", port), Handler)
    http.monitor = Monitor()
    return http


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--port", type=int, default=18780)
    p.add_argument("--open", action="store_true", help="Open your default browser")
    p.add_argument("--check", action="store_true", help="Read-only provider self-check")
    args = p.parse_args()
    if args.check:
        d = Monitor().overview()
        assert 0 <= d["sample"]["cpuPercent"] <= 100
        assert 0 <= d["sample"]["ramPercent"] <= 100
        assert d["inventory"]["os"]
        print("PASS:", d["inventory"]["os"], "CPU, RAM, inventory and advisor; local-only")
        return
    if not 1024 <= args.port <= 65535:
        p.error("Port must be 1024–65535")
    try:
        with make_server(args.port) as server:
            url = f"http://127.0.0.1:{server.server_port}/"
            print(f"Nordl PC Control Center {VERSION} — {url}\nCtrl+C stops this dashboard only.", flush=True)
            if args.open:
                webbrowser.open(url)
            server.serve_forever(poll_interval=.5)
    except KeyboardInterrupt:
        print("Dashboard closed.")
    except OSError as exc:
        p.exit(1, f"Could not bind local dashboard: {exc}. No existing listener was stopped.\n")

if __name__ == "__main__":
    main()
