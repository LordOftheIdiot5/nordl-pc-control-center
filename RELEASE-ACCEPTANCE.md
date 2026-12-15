# 1.0 release candidate acceptance
This is a candidate, not a universal stable release. No feature should silently convert missing values to zero.
- 0.3: DXGI LUID inventory and measured WDDM adapter/engine counters; NVIDIA and Linux AMD/Intel driver-dependent paths. Real multi-vendor hardware matrix pending.
- 0.4: Windows reliability counters; Linux NVMe and bounded internal ATA smartctl reads, non-waking ATA standby option. ATA wear unknown. No remaining-life prediction.
- 0.5: local HWiNFO CSV follow with File System Access API where supported, bounded tail reading; Linux native sensors.
- 0.6: opt-in GPU, selected CSV channel and aggregate disk throughput history; bounded session memory. Native power is available only when logged by HWiNFO.
- 0.7: repeated dedicated-memory pressure review; no guaranteed compatibility or purchases.
- 0.8: unsigned Windows source installer, standalone CI build, DEB, portable Linux source archive. Fedora RPM not yet implemented.
- 0.9: unit/endpoint/packaging checks; browser matrix, real hardware matrix, complete standalone installer acceptance and long-session performance still required.
- 1.0: stable tag blocked until remaining acceptance gates are verified.
