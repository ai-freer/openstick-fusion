# OpenStick Fusion · Fusion3s

[中文](README_CN.md) · [Compatibility and usage](docs/debian-13-migration.md) · [Field report](reports/field-report.md) · [Offline build](docs/build.md) · [Community thread #106](https://github.com/OpenStick/OpenStick/issues/106)

**Fusion3s turns a Snapdragon 410 (MSM8916) Wi-Fi stick into a standalone Debian 13.8 arm64 server.** Our UFI001C-compatible unit booted from native ext4 on wall power without a host computer. It uses Wi-Fi for networking.

We tested one upgraded stick with 2 GiB RAM, 32 GB eMMC and no SIM slot.

| Fusion3s | Configuration and verification |
|---|---|
| [Linux 6.18.71-ufi-fusion3s](kernel/fusion3s.config) | 164 modules, Wi-Fi, TUN and dual-stack policy routing. BBR and FQ by default |
| [Native root](rootfs/native/README.md) | ext4 on p15 mounts directly at `/` without loop. A one-shot request can return the stick to Fastboot on a clean reboot |
| [RAM tools](docs/build.md) | Diagnostics reports over USB serial. Rescue exports storage read-only. Fusion3s passed 18/18 QEMU cases |

In a [synthetic VM comparison](reports/field-report.md), native ext4 reduced median write volume by 14.6% relative to the loop layout. This result does not establish eMMC lifetime.

**What can I download?** The repository contains the kernel configuration, device tree, RAM tool sources, boot templates and [test data](evidence/README.md). It omits flashable images, the assembled server initramfs, Debian root filesystem, firmware, calibration and installer. Select `--fusion3s` explicitly when building. The CLI still defaults to Fusion2.

**Read the [recovery limits](docs/recovery.md) before hardware work.** There is no automatic fallback or verified bare-metal restore. Read-only export exposes all exported data to the host. Use a trusted host with automount disabled. Decline initialization, repair and formatting. Stay offline without an independent recovery path.

## Offline checks

Run from the repository root with Python 3.11+. The boot guard and native helper tests also need a C11 compiler (`cc`). These commands require no device and do not launch QEMU.

```sh
python3 -B tests/check.py
python3 -B tests/test_audit.py
python3 -B tests/test_boot_guard.py
python3 -B tests/test_native.py
python3 -B ram/test_reader.py
python3 -B ram/test_vm.py
python3 -B tools/audit.py
```

Independent, source-available community project. Tools use MITNC-1.0 (MIT + NO CLAUDE), the board DTS uses GPL-2.0-only and original documentation uses CC BY 4.0. [Licenses](LICENSE.md) · [Credits](ACKNOWLEDGEMENTS.md) · [Lab security settings](SECURITY.md) · [Audit](docs/audit.md) · [Feedback](CONTRIBUTING.md)

## Update log

**2027-01-03 · USB shutdown and console retention** — On one Fusion3s unit, the status service stopped in under a second with an unread USB serial port. A separate opt-in kernel build enabled the pstore console. Neither of two normal reboot tests recovered a new console log. [Measurements and limits](reports/field-report.md#update-log)

**2026-12-27 · eMMC boot guard** — Fusion3s and native Fusion2 now wait briefly for late boot-area attributes. Both areas must still report read-only in the same round. Four USB-powered boots passed the updated check. The wall-power test predates this change. [Status codes](docs/debian-13-migration.md#update-log) · [Test results](reports/field-report.md#update-log) · [All changes](CHANGELOG.md)
