# 1.0 release scope and acceptance
Stable scope: local read-only CPU/RAM, storage capacity, bounded process/history, advice, supported Windows x64 standalone and Debian-compatible Linux packaging. Optional GPU/SMART/temperature/CSV providers are capability-dependent and may report unavailable. No universal hardware guarantee.
- Windows DXGI/WDDM and Linux NVIDIA/AMD/Intel provider paths; actual AMD and integrated graphics inventory observed on owner Windows PC in RC1. Physical multi-vendor and SSD matrix remains community testing, not a certification.
- Windows reliability counters; limited native Linux NVMe/ATA smartctl reads. No ATA wear or remaining-life prediction.
- Local HWiNFO import/follow where browser supports File System Access. No bundled proprietary software, no background service.
- Automated OS/Python matrix, HTTP/security, browser and package checks; stable publication requires green exact-head CI.
- Installer acceptance exercises actual install, shortcut, duplicate-refusal, executable check and uninstall in isolated Windows CI. Debian install/remove in isolated Linux CI. No signed packages; no Fedora RPM or macOS certification.
- Accelerated retention stress tests simulate 7,200 observations and verify bounded storage; not a real multi-hour hardware soak.
- No remote telemetry or automatic destructive maintenance. On unsupported providers, unknown remains unknown.
