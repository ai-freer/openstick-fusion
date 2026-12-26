# OpenStick Fusion · Fusion3s and Fusion2

[中文](README_CN.md) · [Compatibility and usage](docs/debian-13-migration.md) · [Field report](reports/field-report.md) · [Offline build](docs/build.md) · [Community thread #106](https://github.com/OpenStick/OpenStick/issues/106)

**Debian 13.8 arm64 runs on a standalone Snapdragon 410 (MSM8916) Wi-Fi stick.** This UFI001C-compatible unit has 2 GiB RAM, 32 GB eMMC and Wi-Fi only. Fusion3s is the default. Native Fusion2 provides a temporary fallback on the same root, so switching kernels cannot roll back data.

**Boot guard update.** Both profiles now wait briefly for missing eMMC boot-area attributes. Startup continues only if `boot0` and `boot1` both report read-only in the same check. All four USB-powered boots on this one unit passed the updated guard. The standalone wall-power test predates the update. [Guard rules](rootfs/native/README.md) · [Test scope](reports/field-report.md)

| Fusion3s | Configuration and verification |
|---|---|
| [Linux 6.18.71-ufi-fusion3s](kernel/fusion3s.config) | 164 modules, Wi-Fi, TUN and dual-stack policy routing. BBR and FQ by default |
| [Native root](rootfs/native/README.md) | ext4 on p15 mounts directly at `/` without loop. A one-shot request can return the stick to Fastboot on a clean reboot |
| [RAM tools](docs/build.md) | Diagnostics reports over USB serial. Rescue exports storage read-only. Fusion3s passed 18 QEMU cases |

**What can I download?** The repository contains the kernel configuration, device tree, RAM tool sources, boot templates and [test data](evidence/README.md). It omits flashable images, the assembled server initramfs, Debian root filesystem, firmware, calibration and installer. Select `--fusion3s` explicitly when building. The CLI still defaults to Fusion2.

**Read the [recovery limits](docs/recovery.md) before hardware work.** There is no automatic fallback or verified bare-metal restore. Read-only export exposes all exported data to the host. Use a trusted host with automount disabled. Decline initialization, repair and formatting. Stay offline without an independent recovery path.

## Offline checks

Run from the repository root with Python 3.11+. The boot guard test also needs a C11 compiler (`cc`). These commands require no device and do not launch QEMU.

```sh
python3 -B tests/check.py
python3 -B tests/test_audit.py
python3 -B tests/test_boot_guard.py
python3 -B ram/test_reader.py
python3 -B ram/test_vm.py
python3 -B tools/audit.py
```

Independent, source-available community project. Tools use MITNC-1.0 (MIT + NO CLAUDE), the board DTS uses GPL-2.0-only and original documentation uses CC BY 4.0. [Licenses](LICENSE.md) · [Credits](ACKNOWLEDGEMENTS.md) · [Lab security settings](SECURITY.md) · [Audit](docs/audit.md) · [Feedback](CONTRIBUTING.md)
