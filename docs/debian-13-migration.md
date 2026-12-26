# Debian 13 on a Snapdragon 410 Wi-Fi stick · Fusion3s compatibility and usage

[中文](debian-13-migration.zh-CN.md) · [Field report](../reports/field-report.md) · [Build guide](build.md) · [OpenStick #106](https://github.com/OpenStick/OpenStick/issues/106)

**Fusion3s boots Debian 13.8 arm64 on one UFI001C-compatible stick without a host computer.** This headless server runs Linux `6.18.71-ufi-fusion3s` and connects over Wi-Fi. You can rebuild the kernel and RAM tools offline. The repository has no complete system image or installer.

## Will it work on my stick?

Only one upgraded MSM8916 device has been tested. It has LK1ST, 2 GiB RAM, 32 GB eMMC and no SIM slot. The device tree identifies it as `thwc,ufi001c`. The PCB revision remains unconfirmed.

The [RAM tool profile](../ram/board.h) expects **61,071,360 logical sectors of 512 bytes**. Even matching capacity, device tree and sector count cannot establish the partition layout, button wiring or radio calibration of another board. Start with offline checks.

## How does Fusion3s boot and connect?

The boot path on this unit is **LK1ST → p12 boot image → server initramfs → native ext4 on p15 → Debian**. The server mounts p15 directly at `/` without loop. Partition numbers apply only to this unit.

The [kernel profile](fusion3s.md) retains Wi-Fi, USB, TUN and dual-stack policy routing. BBR and FQ are the defaults. WireGuard, CAKE and USB NCM were exercised in a VM and require configuration. Module signing remains disabled. See [security settings](../SECURITY.md).

## What can I do without Wi-Fi?

| Goal | Tool and limits |
|---|---|
| Check startup | Diagnostics reports memory, eMMC, GPT and TUN over USB serial. The reader confirms receipt by default. Use `--fusion3s --strict` for automated checks. Diagnostics leaves Wi-Fi off |
| Read storage | Rescue exports the eMMC user area and eligible hardware boot areas read-only. Use a trusted host with automount disabled. Decline initialization, repair and formatting |
| Return to Fastboot | A running server can honor a one-shot request during a clean reboot. A damaged root or failed boot can block this path |

Both RAM tools require a working boot entry. The [native boot templates](../rootfs/native/README.md) omit device-specific inputs. Journal replay can write to storage. Never substitute a RAM image for the server boot image.

## Can I roll back?

A native Fusion2 boot can use the same p15. Switching kernels cannot restore files. The original loop boot image expects the former inner file, so restoring the old p12 alone would fail. Keep boot and root backups paired. Automatic failover is unavailable and physical restoration remains unverified. [Recovery limits](recovery.md)

## How do I verify the build?

Follow the [offline build guide](build.md) with `--fusion3s` for the kernel, RAM tools and VM tests. The CLI still defaults to Fusion2. Compare [artifact fingerprints](../evidence/fusion3s.json) and look for `18/18` in the full suite. Stop here without an independent recovery path.

[Original migration account](https://github.com/ai-freer/openstick-fusion/blob/71fd0bbc8cd07dfc5364b427b29d6363202b3d99/docs/debian-13-migration.md) · [Credits](../ACKNOWLEDGEMENTS.md) · OpenStick Fusion contributors · [CC BY 4.0](../LICENSE.md)
