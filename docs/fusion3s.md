# Fusion3s · Kernel and boot configuration / 内核与启动配置

**Linux `6.18.71-ufi-fusion3s` · Debian 13.8 arm64 · MSM8916**

[Usage](debian-13-migration.md) · [使用与兼容性](debian-13-migration.zh-CN.md) · [Field report](../reports/field-report.md) · [实测报告](../reports/field-report.zh-CN.md)

| Component / 组件 | Fusion3s |
|---|---|
| [Kernel](../kernel/fusion3s.config) | 164 modules · 12,312,584-byte Image · 32-bit compatibility · Wi-Fi, eMMC, thermal sensors, USB ACM, mass storage, TUN |
| [Board](../kernel/fusion.dts) | UFI001C-compatible · 2 GiB RAM · 32 GB eMMC · Wi-Fi only |
| [Root](../rootfs/README.md) | Native ext4 on p15 → `/` · Debian 13.8 arm64 · no loop |
| [Volatile storage](../rootfs/native/run-fusionvolatile.mount) | 16 MiB tmpfs for selected rebuildable cache and heartbeat files / 仅供指定的可重建缓存和心跳文件 |
| Network / 网络 | IPv4 + IPv6 policy routing · BBR + FQ by default · CAKE, WireGuard and nftables reject modules · USB NCM support |
| [eMMC boot guard](../rootfs/native/README.md) | Fusion3s + native Fusion2 · both boot areas must report read-only in the same round before root mount / 挂载根分区前须同轮确认两个启动区均为只读 |
| [BootOnce](../rootfs/native/README.md) | One-shot Fastboot request on clean reboot / 正常重启时一次性返回 Fastboot |

[Build offline](build.md) with `--fusion3s` and compare [artifact fingerprints](../evidence/fusion3s.json). Kernel support alone does not configure network services. The native server initramfs can write during journal replay. Its templates omit device identity and filesystem identifiers. The RAM tools cannot replace it. [Recovery limits](recovery.md) · [Security](../SECURITY.md)

[离线构建](build.md)时指定 `--fusion3s`，核对[产物指纹](../evidence/fusion3s.json)。网络功能需另行配置。服务器启动时回放日志可能写盘。启动模板缺少设备身份和文件系统标识，RAM 工具不能替代服务器 initramfs。[恢复边界](recovery.md) · [安全说明](../SECURITY.md)
