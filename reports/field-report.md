# Fusion3s field report · Snapdragon 410 / Debian 13.8 arm64

[中文](field-report.zh-CN.md) · [Compatibility and usage](../docs/debian-13-migration.md) · [Evidence index](../evidence/README.md)

**Fusion3s booted Debian 13.8 arm64 on a Snapdragon 410 (MSM8916) Wi-Fi stick without a host computer.** Linux `6.18.71-ufi-fusion3s` mounted native ext4 on p15 directly, without a loop device.

## What worked on hardware?

We tested one UFI001C-compatible stick with 2 GiB RAM, 32 GB eMMC and Wi-Fi only.

- **Standalone boot.** The stick booted on wall power. At inspection systemd reported `running` and zero failed units. This test predates the [December 27 update](#update-log).
- **Maintenance and fallback.** Fusion3s and native Fusion2 both returned to Fastboot on a one-shot request. Native Fusion2 can temporarily boot the same p15. Switching kernels cannot roll back data.
- **Still unverified.** Automatic recovery after unexpected power loss, long-term availability, bare-metal restore and other boards.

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

## Update log

### 2027-01-03 · USB serial close and restart diagnostics

On the same USB-powered Fusion3s stick, an idle host could leave bytes queued on the gadget serial port. The service was in Linux 6.18.71 `gs_close` during shutdown. That path can wait 15 seconds on the last close even with nonblocking writes. Each final notification can encounter its own wait. The historical delay after the journal stopped was not timed per notification.

With the [updated helpers](../rootfs/native/README.md) and status sender, three stops with a nonempty queue took 0.26–0.28 seconds, down from about 16 seconds in a separate run. Three test notifications took 0.62 seconds total without a reader. With a reader, all three arrived in order. A reboot with the host attached and no reader took 23.7 seconds from the command to SSH access with a new boot ID. The shutdown timeout was unchanged.

The PM8916 watchdog exposed a range of 1–127 seconds. The hardware watchdog rejected the system manager’s ten-minute request during reboot. After setting `RebootWatchdogSec=120s`, both shutdown stages reported a two-minute hardware timeout. This only covers the reboot phase. No hang was induced.

A separate [console build](../docs/build.md) retained the same kernel release and matched all 164 installed modules byte for byte. Three QEMU warm restarts with a synthetic initramfs recovered their markers. On hardware, a marker survived one Fastboot round trip, but portions of the recovered text differed from the original journal. Neither a normal restart with the default cold policy nor one requesting warm reset yielded a fresh console record. Three further Fastboot trials, one per memory location including the baseline, also yielded none. Each input was confirmed in the prior boot's journal. Crash capture remains unreliable on this board. The results do not establish a physical RAM fault. No panic, watchdog reset or power loss was tested.

**2026-12-27 · eMMC boot guard** — All four USB-powered boots on the same stick passed the updated check. We have yet to repeat the wall-powered cold boot with this change.

| Boot path after the update | Boots | Both boot areas confirmed read-only |
|---|---:|---|
| Temporary Fusion3s | 2 | First check on both boots |
| Temporary native Fusion2 | 1 | Second check after one requested 20 ms wait |
| Normal reboot to default Fusion3s | 1 | First check |

The record cannot identify which attribute was late on Fusion2. An earlier boot stopped at `board-8` without recording an error code. Delaying the attributes reproduced the stop in QEMU. The original hardware cause remains unknown.

### Boot guard verification

The [updated guard](../rootfs/native/README.md) waits only for read-only attributes that have yet to appear. The `ROCHECK` line before `STOP=board-8` distinguishes timeouts, writable areas and read errors. [QEMU fault injection](../evidence/boot-guard.tsv) covered 20 cases per profile, including one previous-build control. For each updated profile, 5 cases passed the check and 14 stopped as expected. Each also completed a separate Debian VM boot with staggered attribute availability. The RAM cases above are counted separately.
