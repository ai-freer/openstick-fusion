# OpenStick Fusion

**在一根 2 GiB 骁龙 410 随身 Wi-Fi 上运行 Debian 13** · [English](README.md) · [实测报告](reports/field-report.zh-CN.md) · [测试数据](evidence/README.md) · [复建核对](evidence/reproduction.md) · [公开前审计](docs/audit.md)

**[Fusion3s · 原生 Debian 13](docs/fusion3s.md)** 已用于日常运行。这台设备的内核构建含 164 个模块，直接挂载 p15 作为根分区。下方实测表记录此前的 Fusion2 系统。[两版离线构建方法](docs/build.md)。

**[一根骁龙 410 随身 Wi-Fi 如何独立启动 Debian 13](docs/debian-13-migration.zh-CN.md)** · [English](docs/debian-13-migration.md)

从整盘冷备到墙插启动，记录我们怎样通过 USB 排查无网故障、定位策略路由问题，以及如何在试运行后回到 Debian 11。

**源码可见** · [分组件许可](LICENSE.md) · 项目工具采用 MITNC-1.0（MIT + NO CLAUDE），设备树采用 GPL-2.0-only，原创文档采用 CC BY 4.0。

> **单板实验，建议先做离线验证。** 本版提供内核适配源码、RAM 工具和实测记录。未包含完整服务器 initramfs、Debian 根文件系统、固件和安装器，无法仅凭本仓库重建整台服务器。内核使用[实验安全配置](SECURITY.md)。
>
> **只读导出仍会向主机暴露全部导出数据。** 请使用可信主机并关闭自动挂载，拒绝初始化、修复或格式化。设备没有自动回退，未验证裸机写回。没有独立恢复路径时，请停在离线测试。参阅[恢复边界](docs/recovery.md)。

这根 UFI001C 兼容棒子没有屏幕。换内核后，要是 Wi-Fi 起不来，怎么知道系统停在了哪一步？

我们做了两个从内存运行的 USB 工具，一个负责报告硬件状态，一个负责只读导出存储。随后用独立的根文件系统镜像试跑 Debian 13，保留旧根分区，最后切换了默认启动。这里记录一台 2 GiB RAM、32 GB eMMC 扩容设备的实测过程。

| 项目 | 结果 |
|---|---|
| Linux 6.18.71-ufi-fusion2 + Debian 13.8 arm64 | 脱离电脑，墙插供电冷启动成功 |
| Diagnostics | USB 串口报告 2,048 MiB 内存、主备 GPT、TUN 和存储只读状态 |
| Rescue | 只读导出 eMMC 用户区和两个硬件启动区，六处回读与冷备一致 |
| 日常运行 | 机主反馈 13 天使用稳定，附早期两次有记录的实测采样 |
| 尚未确认 | 物理按键进入 Fastboot、EDL 读写、裸机恢复和其他板型 |

第一次来，建议先读[中文实测报告](reports/field-report.zh-CN.md)和[恢复边界](docs/recovery.md)。开发者可查看[构建方法](docs/build.md)、[Debian 包清单与启动设计](rootfs/README.md)，或在仓库根目录用 Python 3.11 以上版本离线自检。

```sh
python3 -B tests/check.py
python3 -B tests/test_audit.py
python3 -B ram/test_reader.py
python3 -B ram/test_vm.py
python3 -B tools/audit.py
```

Diagnostics 默认只确认收到了报告。自动判定请使用[严格模式并核对退出码](docs/build.md)。字段匹配无法证明设备身份或允许刷写。

第一版包含源码与脱敏实测数据。没有一键刷机包、专有固件、板级校准、引导器、私人磁盘或安装器。RAM 工具仅针对 **61,071,360 个 512 字节逻辑扇区**。同为 32 GB，实际容量也可能不同。

这是独立社区项目，与上游没有官方隶属关系。感谢[原始贡献者](ACKNOWLEDGEMENTS.md)。另见[许可说明](LICENSE.md)、[安全边界](SECURITY.md)和[其他板型反馈模板](CONTRIBUTING.md)。
