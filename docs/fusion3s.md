# Fusion3s · Debian 13 on native ext4

**2026-12-26 · One UFI001C-compatible 2 GiB / 32 GB device.** The operator has moved daily use to `6.18.71-ufi-fusion3s`. Fusion3s is the slim production build. The earlier unsuffixed Fusion3 was a comparison build. [Fusion2 history](debian-13-migration.md) covers the earlier loop-based trial.

## What changed

| Layer | Fusion2 trial | Fusion3s default |
|---|---|---|
| Kernel | Linux 6.18.71, 262 modules | Same upstream inputs and board DTB, 164 modules |
| Root | Inner 6 GiB ext4 file on p15, mounted via loop | Debian 13.8 arm64 directly on native p15 ext4, no loop |
| Boot | Earlier loader image expects a nested filesystem | Native server initramfs with one-shot bootloader request |
| Temporary data | Application-dependent | 16 MiB tmpfs for opted-in, rebuildable cache and heartbeat files |
| Maintenance | Working boot path required | A separate native Fusion2 boot can use the same p15 |

[Final configuration](../kernel/fusion3s.config) keeps Wi-Fi, temperature sensing, eMMC, USB ACM, mass storage, TUN and dual-stack routing. Size optimization and removal of graphics, sound, Bluetooth and other unused drivers bring Image to 12,312,584 bytes. This profile targets a headless server. It retains 32-bit compatibility. Default TCP and qdisc are BBR and FQ. CAKE, WireGuard and nftables reject support ship as modules. NCM support alone does not create a maintenance interface or configure access.

## What was exercised

- **Single board.** The native Fusion2 fallback and Fusion3s booted the shared root. Both returned to Fastboot on a one-shot request. The operator switched the default to Fusion3s and confirmed service startup. The previous wall-power samples and 13-day observation belong to Fusion2. No claim of unattended recovery from physical power loss or a failed bootloader.
- **Offline rebuild.** The in-tree kernel builder reproduced Image, DTB, resolved config, module indexes and all 164 module payloads. Module archive timestamps differed. Each profile passed the same 18 RAM cases, including expected refusals. These use QEMU virt and synthetic media.
- **Separate lab tests.** A Debian guest with a temporary overlay exercised policy routing, CPU controls, CAKE, WireGuard and simulated USB NCM. Each virtual link transferred 1 MiB with a data check. This measures functionality, not real radio or USB throughput. [Build and guest results](../evidence/fusion3s.json)
- **Storage comparison.** Two batches of five runs per layout used synthetic writes on equal-sized guest disks with noatime, the same cache policy and ordered journaling. Median writes including mount and unmount fell from 3,380 to 2,888 KiB. Median completed writes were 436 and 234, flushes 222 and 170. This is a block-layer comparison, with no estimate of flash lifetime. [20 observations](../evidence/native-io.tsv)

## Boot and recovery boundaries

[Native templates](../rootfs/native/README.md) document the single-board checks, journal replay and clean shutdown path. They omit device identity, filesystem identifiers and the private image assembler. Server boot can write p15, including during journal recovery. The [RAM tools](build.md) remain independent. Do not install a RAM image as the server boot image.

The fallback needs an intact native p15 and a working bootloader entry. Both kernels see the same data. Reverting the old boot partition alone would leave it expecting the former loop layout. Keep matching backups of boot and root together. The presence of the older Debian 11 partition does not provide automatic failover. [Recovery limits](recovery.md)

## 中文记录

当前生产内核为精简版 Fusion3s，早期 Fusion3 仅作对照。Debian 13.8 直接使用 p15 原生 ext4。保留的原生 Fusion2 和 Fusion3s 共用这份根文件系统。两个内核都验证过一次性返回 Fastboot，默认启动已切换到 Fusion3s。这个回退入口依赖可用的引导器和健康的根分区，不能回滚业务数据。只恢复旧的双层布局启动分区会造成根文件系统不匹配。

系统默认使用 BBR 和 FQ。WireGuard、CAKE、NCM 的功能记录来自独立虚拟机实验，不能推断真实无线吞吐或远程访问能力。合成负载下，两种布局各 10 轮，写入量中位数由 3,380 KiB 变为 2,888 KiB。旧报告中的墙插采样和 13 天反馈仍归 Fusion2。未验证实机异常掉电后无人值守恢复。

[离线构建](build.md)与[原生启动模板](../rootfs/native/README.md)分别说明可复建部分和私有输入边界。没有提供生产镜像、设备身份、文件系统标识、服务配置或刷写工具。
