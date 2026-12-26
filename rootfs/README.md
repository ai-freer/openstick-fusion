# Fusion3s · Debian 13.8 arm64 root filesystem

**LK1ST → p12 boot image → server initramfs → p15 ext4 → `/`** on the tested device. The [native boot templates](native/README.md) show the checks, journal handling and shutdown sequence. Journal replay can write to p15. BootOnce requires a clean reboot. There is no automatic failover.

The repository omits the assembled initramfs, root image, radio firmware, calibration, device identifiers and service configuration. The [194-package inventory](packages.tsv) describes a clean candidate, not the running server. Rebuilding requires a separate signed package index and version resolution.

The original loop-based boot expects a file inside p15. Keep the boot image and its matching root layout together. Never write the old inner image directly to p15. [Recovery limits](../docs/recovery.md)

**中文**　样机将 p15 原生 ext4 直接挂载为根。启动时回放日志可能写盘，一次性返回 Fastboot 依赖正常重启。仓库只提供[启动模板](native/README.md)和候选系统的包清单，不含可安装的系统。旧版 loop 启动镜像依赖 p15 内的文件，须配套保存启动镜像和根布局。不要把旧内层镜像直接写到 p15。[恢复边界](../docs/recovery.md)
