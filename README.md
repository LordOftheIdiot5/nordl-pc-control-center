# Nordl PC Control Center

**v1.0.0 — local monitoring edition** — a local, read-only system monitoring dashboard with an evidence-based hardware upgrade advisor. MIT licensed. Built for Windows and Linux; macOS support is experimental and not verified in this release.

This is a clean public edition, not a mirror of the private Nordl infrastructure dashboard. It has its own code, Git history, local port and data boundary. It never needs an online account or external API.

## Features

- Real CPU utilization and physical RAM pressure; available memory and core count.
- Measured, gap-aware session graphs, with 5-minute, 30-minute, 1-hour and 2-hour view ranges. One measured point per observed minute feeds the advisor (last hour); at most 1,200 chart samples are held.
- Capacity readings for supported local filesystems only. Network mounts and directory scanning are excluded.
- On-demand, bounded application-name memory groupings (partial samples marked) and temperatures, if the OS exposes a supported sensor provider.
- Hardware upgrade advisor comparing observed memory, CPU and storage pressure. It explicitly marks incomplete evidence, doesn't assume compatibility, and never buys or changes anything.
- Self-contained accessible browser UI, no analytics, CDN assets, remote data, or persistent telemetry.

## Download packages

The release provides an unsigned standalone Windows x64 ZIP (no separate Python installation), an optional source installer (Python 3.10+ and internet/PyPI required), and Debian/Ubuntu .deb (Python and python3-psutil required). Extract the standalone ZIP and run Install-Standalone.cmd for a per-user installation, or Start-Nordl.cmd for portable use. Close the app before running Uninstall-Standalone.cmd. The source ZIP uses Install-Windows.cmd. It installs per-user with explicit confirmation, refuses overwrite, does not start services, and has no automatic startup. On Debian-compatible systems use `sudo apt install ./nordl-pc-control-center_1.0.0_all.deb`, then `nordl-pc-control-center --open`. Verify SHA256SUMS.txt. Standalone Windows x64 ZIP is built by CI. Windows packages are unsigned; verify the SHA256 checksum and publisher before running. Fedora RPM is not included. Linux tar archive is source-based.

## Run locally

Python 3.10+ and the single dependency psutil are required. No administrator rights or background service. Use a dedicated virtual environment.

### Windows (PowerShell)

```powershell
git clone https://github.com/LordOfTheIdiot5/nordl-pc-control-center.git
cd nordl-pc-control-center
py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe app.py --open
```

### Linux

```bash
git clone https://github.com/LordOfTheIdiot5/nordl-pc-control-center.git
cd nordl-pc-control-center
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py --open
```

On distributions where venv is absent, install the distribution's Python venv support first. If you do not want the browser opened automatically, omit `--open` and visit **http://127.0.0.1:18780/**. If another local program uses the port, use `--port 18781`. The program never takes ownership of an occupied port. Press Ctrl+C in its own terminal to stop it; closing the browser stops sampling but not the terminal server. History disappears when the server exits.

## Test

Activate the virtual environment, or use its Python as above.

```bash
python app.py --check
python -m unittest discover -s tests -v
node --check web/app.js  # optional syntax check; Node is not needed to run the app
```

## Supported platforms and boundaries

| Feature | Windows | Linux |
|---|---|---|
| CPU/RAM, history, advisor | Yes | Yes |
| Supported local storage capacity | Yes | Yes |
| On-demand process name/RSS groups | Yes | Yes |
| Temperatures from existing OS provider | Often unavailable | When supported |
| GPU/VRAM | NVIDIA when supported; Windows DXGI / WDDM counters, busiest reported engine | NVIDIA and AMD/Intel sysfs when supported |
| SSD health / temperature | Windows Storage Management when exposed | NVMe/ATA health where readable; native temperature and optional smartctl |
| Existing HWiNFO CSV | Local browser import; optional follow in compatible Chromium browsers | CSV import; native temperatures when supported |
| Automatic cleanup/service control | Not offered | Not offered |

Container or virtual-machine metrics may reflect the environment visible to its OS rather than host hardware. Sensor channels are not assigned to physical devices without evidence. The app does not infer a GPU or SSD health score from missing data, promise performance gains, or assert a specific upgrade is compatible. RSS groups may double-count shared memory.

**Security:** the web server binds only to IPv4 loopback and rejects wrong Host and cross-origin API requests. It serves a fixed asset and read-only API allowlist, with CSP and no remote assets. It is not a multi-user or remote monitoring server; do not forward the port, expose it publicly, or place it behind a proxy. A local program running with the same user's privileges can access the local endpoint. No credentials, raw process arguments, network identifiers, persistent telemetry, personal inventory or private repository metadata are distributed.

## Roadmap

- Validate GPU/VRAM and SMART across real hardware; expand Linux ATA wear support.
- Broader hardware acceptance and browser follow-mode verification.
- Optional local persistent aggregate history with retention settings.
- Signed downloadable packages and broader hardware/OS acceptance testing.

Each feature must keep the local-only read-only security boundary. No release claims for untested platforms.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md). Report bugs using synthetic or redacted samples only. Do not attach raw telemetry, process lists, private paths, or credentials. License: [MIT](LICENSE).

## Release acceptance
See [RELEASE-ACCEPTANCE.md](RELEASE-ACCEPTANCE.md). Stable scope is the tested core monitoring and packaging paths; optional hardware integrations are best-effort and not a universal compatibility guarantee.
