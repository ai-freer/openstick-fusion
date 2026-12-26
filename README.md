# OpenStick Fusion

**Debian 13 on a 2 GiB Snapdragon 410 Wi-Fi stick** · [中文](README_CN.md) · [Field report](reports/field-report.md) · [Test data](evidence/README.md) · [Rebuild results](evidence/reproduction.md) · [Release audit](docs/audit.md)

**[Fusion3s · Native Debian 13](docs/fusion3s.md)** runs the daily server with 164 modules and a native p15 root. The measurements below describe the previous Fusion2 system. [Build either profile offline](docs/build.md).

**[How we booted Debian 13 without a host computer](docs/debian-13-migration.md)** · [中文版](docs/debian-13-migration.zh-CN.md)

Follow the migration from a cold backup to a wall-powered boot, including USB diagnostics, a routing failure and a trial run that returned to Debian 11.

**Source available** · [Component licenses](LICENSE.md) · Project tools use MITNC-1.0 (MIT + NO CLAUDE). The board DTS uses GPL-2.0-only and original documentation uses CC BY 4.0.

> **One board, offline first.** This preview provides kernel and RAM tool sources and measurements. It omits the assembled server initramfs, Debian filesystem, firmware and installer. It cannot reproduce the entire installed system. The kernel uses a [lab security configuration](SECURITY.md).
>
> **Rescue exposes all exported data even in read-only mode.** Use a trusted host with automount disabled. Decline initialization, repair and format prompts. There is no automatic rollback or verified physical restore. Stop at offline testing without an independent recovery path. Read the [limits](docs/recovery.md).

An independent community project for one UFI001C-compatible MSM8916 device with upgraded RAM and eMMC. A headless server has a particularly unforgiving failure mode. If a kernel change breaks Wi-Fi, how do you find out what happened?

We built two tiny RAM environments, tested them over USB and used a separate filesystem image to try Debian without replacing the old root. This source preview documents what worked, including the limitations of the recovery path.

| On the bench | Result |
|---|---|
| Linux 6.18.71-ufi-fusion2 + Debian 13.8 arm64 | Booted on wall power with no computer attached |
| Diagnostics | Reported 2,048 MiB, both GPTs, TUN and read-only storage over USB serial |
| Rescue | Exported the user area and two hardware boot areas read-only. Six regions matched the cold backup |
| Home use | 13 days reported stable by the owner. Two early instrumented samples are available |
| Still unverified | Physical Fastboot key sequence, EDL storage access, bare-metal restore, other boards |

**Start with the [field report](reports/field-report.md)** if you are troubleshooting a stick. Developers can [rebuild the kernel and RAM tools](docs/build.md), [inspect the Debian package set](rootfs/README.md), or run local checks with Python 3.11+ from the repository root.

```sh
python3 -B tests/check.py
python3 -B tests/test_audit.py
python3 -B ram/test_reader.py
python3 -B ram/test_vm.py
python3 -B tools/audit.py
```

The default Diagnostics reader reports frame reception only. For automated checks use [strict mode and its exit codes](docs/build.md). A matching report cannot identify the physical board or authorize a write.

The repository contains source and curated measurements. It ships no flashable images, proprietary firmware, board calibration, bootloader, private disks or installer. The RAM tools target **61,071,360 logical sectors of 512 bytes**. Even two devices sold as “32 GB” can differ. See [recovery limits](docs/recovery.md) before attempting any hardware work.

Community work made this possible. See [upstream credits](ACKNOWLEDGEMENTS.md), [licensing](LICENSE.md), [safety](SECURITY.md) and [how to report another board](CONTRIBUTING.md). This project is unaffiliated with the upstream projects.
