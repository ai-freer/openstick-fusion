# Debian 13 on a 2 GiB / 32 GB Snapdragon 410 Wi-Fi stick

[中文](field-report.zh-CN.md) · [Project](../README.md) · [Measurements](../evidence/README.md)

The last test was to unplug the stick from the Mac and power it from a wall adapter. Until then, the computer could supply a temporary kernel. On the wall, the stick had to find its own root filesystem, associate with Wi-Fi and bring the services back.

It did. **The owner reports 13 days of stable use after the conversion.** The two instrumented samples below cover the beginning of one boot. They cannot establish 13 days of uninterrupted uptime, a reboot count for the whole period or an availability percentage. This report covers one unit.

## Test unit

| Component | Observation |
|---|---|
| Platform | MSM8916, four Cortex-A53 cores, ARM64, LK1ST |
| Board | UFI001C-compatible, DT compatible string `thwc,ufi001c`. PCB marking unconfirmed. No SIM slot |
| RAM | 2,048 MiB in the device tree, 2,025,456 KiB MemTotal in 6.18 Diagnostics |
| eMMC | 61,071,360 × 512 bytes, about 29.12 GiB of user area plus two 4 MiB hardware boot areas |
| Original | Debian 11.2, 5.15.0-handsomekernel+ |
| Default boot tested | Debian 13.8, 6.18.71-ufi-fusion2, wall power with no host computer |

The compatible string comes from the loaded device tree. A matching string does not identify the button wiring, radio calibration or partition layout of another unit.

## How would we get back?

We entered Fastboot through a normal software reboot from Debian, checked partition sizes and returned to the OS. Pressing the button just after applying power booted Debian on both attempts. Holding it before applying power entered Qualcomm 9008. A Sahara v2 chip information query succeeded. We did not load a programmer or establish EDL access to storage.

The full cold capture used **the original 5.15 kernel with RAM Rescue**. The Mac saw three read-only media. Only the block reader needed administrator access. We read all 31,268,536,320 bytes of the user area and saved both boot areas separately. The three compressed, encrypted files totaled 312.33 MiB. Free-space contents determine compression, so do not use this figure to size storage for another unit.

We restored to ordinary files twice, checked hashes, both GPTs and boot partitions, and ran read-only ext4 checks on p14 and p15. We also copied the entire user area onto a blank virtual disk. The first mount in a second isolated VM failed because its helper kernel lacked the CRC32C module. After adding it, both partitions mounted with `ro,noload`, and selected original ARM64 programs ran inside the restored root. Both VMs used helper kernels. We have not written a backup back to physical hardware.

## Same Debian test root, two kernels

Both builds booted systemd and created a TUN device under QEMU with the same Debian 13.8 test root. The difference surfaced when we tried to install IPv4 and IPv6 rules for a separate routing table.

| VM check | 6.12.112-ufi-lab | 6.18.71-ufi-fusion2 |
|---|---|---|
| systemd and udev | Pass | Pass |
| Matching kernel modules | 256 | 262 |
| Dual-stack policy routing | Both failed | Both passed |
| Service cgroup cpu.max | Absent | Present |

The first 6.18 build had the routing limitation too. We enabled multiple routing tables for both families, FIB_RULES, CFS bandwidth and the required legacy iptables modules. The revised build passed. **Creating a TUN device alone tells you little about policy routing.** The comparison applies only to these configurations.

Fusion2 starts from Linux 6.18.71. It uses Helio's Wi-Fi-only approach and WCN3620 receive checks, along with two multicast filter changes from a community ImmortalWrt patch. The [credits](../ACKNOWLEDGEMENTS.md) identify the revisions. We did not isolate individual patches in an A/B test and cannot attribute stability to a particular change.

## From a RAM boot to wall power

1. **Diagnostics and rescue.** We tried 6.12 and then 6.18. On 6.18 the USB serial report confirmed memory, both GPTs and TUN. Rescue exported three read-only media. The Mac compared the front and rear GPT regions, p11, p12, boot0 and boot1 with the cold backup. All six [ranges](../evidence/hardware.json) matched. This was a partial reread.
2. **Radio in isolation.** A separate RAM environment used this unit's firmware and calibration. Scanning, 2.4 GHz WPA2 authentication, DHCP, gateway access and a deliberate disconnect and reconnect succeeded. The published Diagnostics source leaves Wi-Fi off.
3. **Trial root.** A fresh 6 GiB ext4 image on p15 became the Debian 13 root through a loop device. The original p14 stayed unmounted. Some listeners initially raced address assignment. We added bounded waits. The exit path unmounted the inner root, detached the loop device and unmounted the outer filesystem. The physical unit returned to Debian 11.
4. **Default boot.** After backing up p12 we changed its boot contents and read back the full 64 MiB partition. Normal reboot and wall-powered cold boot succeeded. The new system marked p1–p14 read-only at the partition level. There was no hardware write lock on the whole disk. The old p14 has no automatic fallback menu. The successful trial rollback preceded the default boot change.

## Two samples on wall power

| Same boot | 11 min 52 s | 18 min 02 s |
|---|---:|---:|
| Active units | 17/17 | 17/17 |
| Cumulative restarts across 16 reporting services | 0 | 0 |
| Wi-Fi association in seconds | 703 | 1,073 |
| Signal | −51 dBm | −51 dBm |
| Highest sensor reading at sample time | 52 °C | 48 °C |
| Available memory | 1,736,700 KiB | 1,741,220 KiB |
| Cumulative video service timeouts | 1 | 1 |

The [samples](../evidence/wall-samples.json) showed no storage errors, kernel faults or OOM events. One early local video read timed out and a retry produced sustained data. The later tunnel probe counted 189 and 218 valid fragments across two streams. No frames were retained. Targeted DNS, web and relay probes passed. An HTTP 405 from a peripheral established reachability only. No print job was sent.

## What a second board could tell us

Can the loader report both memory banks, can an operator enter maintenance mode independently of a working OS, and does Wi-Fi reconnect with that board's own calibration? The [report template](../CONTRIBUTING.md) lists the observations that would help. Please keep raw disks, calibration files and full system logs private.
