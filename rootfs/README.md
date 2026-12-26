# Debian 13.8 arm64 · Root filesystem notes

**[Fusion3s now uses native p15](../docs/fusion3s.md).** See the [BootOnce templates](native/README.md). The loop layout below documents the earlier Fusion2 trial. 原生根已替代双层布局，以下保留原试验记录。

[packages.tsv](packages.tsv) lists 194 package names and versions from the clean **candidate** build. It was reviewed separately from the earlier 115-package test root. This historical inventory excludes private applications. Rebuilding requires a separate signed package index and version resolution. Keep network identities and device calibration out of reusable images.

| Layer | Tested arrangement |
|---|---|
| LK1ST → p12 | Android boot image with kernel, appended DTB and a dedicated server initramfs |
| p14 | Original Debian 11 root, unmounted during the new trial |
| p15 | Outer ext4 filesystem holding a 6 GiB sparse ext4 file |
| loop → / | Inner Debian 13.8 root with 262 matching Fusion2 modules |

The original loop-based server initramfs is specific to the partition and filesystem identities on the test unit. It is intentionally omitted. The RAM tools in this repo cannot replace it. The root image, radio firmware, SSH credentials, per-device configuration and live service state are also omitted.

The test build populated a fresh root from verified package metadata, installed matching modules, generated module dependencies, loaded IPv6 and paired the regulatory database with the kernel. New identities and network policy were provisioned separately. The trial used a bounded wait for the required addresses before starting listeners. On shutdown the inner filesystem must be unmounted before releasing the loop device and unmounting p15. Power-loss injection was tested only in a VM.

**中文**　包清单来自无私人配置的候选系统。此前 Fusion2 试运行时，根文件系统位于 p15 上的 6 GiB 稀疏文件，旧 p14 保留且未挂载。内外两层可用空间不能相加。当时默认启动用的 initramfs 依赖样机身份，未随仓库发布。这里的两个 RAM 工具不能替代日常启动镜像。不要把 ext4 文件直接写到 p15。
