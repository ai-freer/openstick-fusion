# Fusion3s field report · Snapdragon 410 / Debian 13.8 arm64

[中文](field-report.zh-CN.md) · [Compatibility and usage](../docs/debian-13-migration.md) · [Evidence index](../evidence/README.md)

**2026-12-27 · Four USB-powered boots passed the updated guard on one stick.** The UFI001C-compatible device has an MSM8916, 2 GiB RAM, 32 GB eMMC and Wi-Fi only. The default kernel is `6.18.71-ufi-fusion3s`. Native Fusion2 can temporarily boot the same ext4 root on p15. Switching kernels cannot roll back data.

## What worked on hardware?

| Boot path after the update | Boots | Both boot areas confirmed read-only |
|---|---:|---|
| Temporary Fusion3s | 2 | First check on both boots |
| Temporary native Fusion2 | 1 | Second check after one requested 20 ms wait |
| Normal reboot to default Fusion3s | 1 | First check |

Both profiles returned to Fastboot on a one-shot request. The record cannot identify which attribute was late on Fusion2. A wall-powered cold boot has yet to be repeated with the new guard. Recovery after unexpected power loss, long-term availability, physical restoration and other boards remain unverified.

**Before the update.** The stick booted on wall power without a host. At inspection systemd reported `running` and zero failed units. A separate attempt during the power change stopped at `board-8`. The previous guard recorded no error code. Delayed attributes reproduced the stop in QEMU, but the cause on hardware remains unknown.

## Boot guard verification

The [updated guard](../rootfs/native/README.md) waits only for read-only attributes that have yet to appear. The `ROCHECK` line before `STOP=board-8` distinguishes timeouts, writable areas and read errors. [QEMU fault injection](../evidence/boot-guard.tsv) covered 20 cases per profile, including one previous-build control. For each updated profile, 5 cases passed the check and 14 stopped as expected. Each also completed a separate Debian VM boot with staggered attribute availability. The RAM cases below are counted separately.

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
