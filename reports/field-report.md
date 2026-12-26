# Fusion3s field report · Snapdragon 410 / Debian 13.8 arm64

[中文](field-report.zh-CN.md) · [Compatibility and usage](../docs/debian-13-migration.md) · [Evidence index](../evidence/README.md)

**2026-12-27 · One physical unit.** A UFI001C-compatible stick (MSM8916, 2 GiB RAM, 32 GB eMMC, Wi-Fi only) now defaults to `6.18.71-ufi-fusion3s`. After a planned power change it booted on wall power without a host, with native ext4 on p15 as root. At inspection systemd reported `running` and zero failed units.

## What worked on hardware?

- **Boot and maintenance.** Fusion3s and a Fusion2 image adapted for native ext4 both booted the same p15 and returned to Fastboot on a one-shot request. Switching kernels cannot roll back data.
- **Interrupted boot.** During the power change, a guard stopped a separate attempt before mounting the root. Automatic recovery after unexpected power loss, physical restoration and other boards remain unverified. There is insufficient long-term evidence to estimate availability.

## Boot timing update · 2026-12-27

The earlier stop was `board-8`. The previous guard sampled the two eMMC boot-area read-only attributes once and did not record the error. Delayed availability reproduces the stop in QEMU. The original cause remains unknown.

After the [guard update](../rootfs/native/README.md), four boots on USB power passed on rounds **1, 2, 1, 1** in order (temporary Fusion3s, temporary Fusion2, temporary Fusion3s, default Fusion3s). Fusion2 requested one 20 ms wait. The records cannot identify which attribute was late. Both profiles returned to Fastboot on request. The default remains Fusion3s with Fusion2 available for temporary fallback. The wall-power observation above predates this change. A wall-powered cold start, power loss and long-term operation with the new guard remain untested.

[QEMU fault injection](../evidence/boot-guard.tsv) covered 20 cases per profile, including one previous-build control each. Both updated profiles also reached Debian in separate full boots with staggered attributes. These checks are separate from the RAM suite.

## Offline verification

| Environment | Fusion3s result |
|---|---|
| [Kernel rebuild](../evidence/fusion3s.json) | Image (12,312,584 bytes), DTB, configuration, module indexes and 164 module payloads matched. Module archive timestamps differed |
| [QEMU RAM suite](../docs/build.md) | 18/18 including 8 Rescue and 10 Diagnostics cases, simulated USB and expected refusals |
| [Debian VM](../evidence/fusion3s.json) | Dual-stack policy routing worked, `cpu.max` was visible and CAKE attached. WireGuard and virtual USB NCM each transferred 1 MiB. Physical throughput remains unmeasured |

## How much less data did native ext4 write?

Equal-sized virtual disks used the same cache policy, `noatime` and ordered journaling. We ran two batches of five trials per layout, including mount and unmount. The table shows medians by layout across [all 20 runs](../evidence/native-io.tsv).

| Layout | Data written | Completed writes | Flushes |
|---|---:|---:|---:|
| Nested ext4 + loop | 3,380 KiB | 436 | 222 |
| Native ext4 | 2,888 KiB | 234 | 170 |

**Native ext4 reduced block write volume by about 14.6% in this synthetic workload.** Daily writes on the stick and eMMC lifetime remain unknown.

The 13 days of owner feedback, two wall-power samples and six storage readbacks in the [historical report](https://github.com/ai-freer/openstick-fusion/blob/71fd0bbc8cd07dfc5364b427b29d6363202b3d99/reports/field-report.md) all refer to Fusion2.
