# 骁龙 410 随身 Wi-Fi 运行 Debian 13 · Fusion3s 与 Fusion2 使用指南

[English](debian-13-migration.md) · [实测报告](../reports/field-report.zh-CN.md) · [构建说明](build.md) · [OpenStick #106](https://github.com/OpenStick/OpenStick/issues/106)

**一台 UFI001C 兼容设备已运行 Debian 13.8 arm64。** 默认内核为 Linux `6.18.71-ufi-fusion3s`，原生 Fusion2 可临时启动同一份系统。仓库提供可离线复建的内核和 RAM 工具，未提供整机镜像或一键安装器。

## 我的棒子能用吗？

目前只验证了这一台 MSM8916 扩容机。引导器为 LK1ST，RAM 为 2 GiB，eMMC 标称 32 GB，无 SIM 卡槽。设备树标识为 `thwc,ufi001c`，实际 PCB 版本未确认。

[RAM 工具的板级参数](../ram/board.h)针对 **61,071,360 个 512 字节逻辑扇区**。标称容量、设备树字符串甚至扇区数相同，都不能证明分区布局、按键和无线校准兼容。其他板型请先做离线验证。

## Fusion3s 如何启动和联网？

这台设备的启动路径为 **LK1ST → p12 启动镜像 → 服务器 initramfs → p15 原生 ext4 → Debian**。p15 直接挂载为 `/`，无需 loop。分区编号仅适用于这台设备。

[内核配置](fusion3s.md)保留 Wi-Fi、USB、TUN 和双栈策略路由。BBR 和 FQ 是默认选项。WireGuard、CAKE 和 USB NCM 的功能验证来自虚拟机，实际使用还需要配置。内核未启用模块签名，详见[安全说明](../SECURITY.md)。

## 遇到 `STOP=board-8` 怎么判断？

Fusion3s 和原生 Fusion2 都在挂载 p15 前检查 eMMC 硬件启动区。新版只在打开从未就绪的只读属性返回 `ENOENT` 时重试。两侧共用最多 100 次等待，每次请求 20 ms，最多检查 101 轮。程序不会修改写保护。

服务器启动记录中的 `ROCHECK` 显示最后一轮状态。检查失败时，它出现在 `STOP=board-8` 之前。

| 读数 | 含义 |
|---|---|
| `try=2 boot0=RO boot1=RO` | 第二轮两侧均为只读，通过此项检查。无法据此确定哪一侧迟到 |
| `MISSING_TIMEOUT` | 等待次数用尽，属性仍未出现 |
| `WRITABLE`、`DISAPPEARED`、无效值或 I/O 错误 | 立即停止。不要跳过保护检查 |

更新的是[服务器 initramfs 中的检查程序](../rootfs/native/README.md)。内核、根文件系统和 RAM 工具未变。只重建 RAM 镜像不会更新服务器。新版已在 USB 供电下验证，墙插独立启动记录来自更新前。

## 断网时能做什么？

| 目标 | 工具与限制 |
|---|---|
| 查启动状态 | Diagnostics 通过 USB 串口报告内存、eMMC、GPT 和 TUN 状态。默认只确认收到报告，自动检查请用 `--fusion3s --strict`。它不启动 Wi-Fi |
| 读出存储 | Rescue 可只读导出 eMMC 用户区和符合条件的硬件启动区。只连接可信主机，关闭自动挂载，拒绝初始化、修复和格式化 |
| 返回 Fastboot | 运行中的服务器可在正常重启时处理一次性请求。根分区损坏或系统无法启动时，这条路径可能失效 |

两个 RAM 工具都需要可用的启动入口。[原生启动模板](../rootfs/native/README.md)缺少设备专属参数，日志回放也可能写盘。不能用 RAM 镜像替代服务器启动镜像。

## 能回退吗？

适配原生根的 Fusion2 能启动同一份 p15，切换内核不会恢复文件。旧版 loop 启动镜像依赖原布局中的内层文件，不能单独恢复旧 p12。启动镜像与根文件系统要配套备份。没有自动回退，裸机写回尚未验证。[恢复边界](recovery.md)

## 如何复核？

按[离线构建说明](build.md)为内核、RAM 工具和 VM 测试显式选择 `--fusion3s`。CLI 默认仍用 Fusion2。对照[构建指纹](../evidence/fusion3s.json)，核对 RAM 测试结果 `18/18`。另用 `python3 -B tests/test_boot_guard.py` 在本机验证启动保护，需 C11 编译器。没有独立恢复入口时，请停在这一步。

[早期迁移记录](https://github.com/ai-freer/openstick-fusion/blob/71fd0bbc8cd07dfc5364b427b29d6363202b3d99/docs/debian-13-migration.zh-CN.md) · [上游致谢](../ACKNOWLEDGEMENTS.md) · OpenStick Fusion contributors · [CC BY 4.0](../LICENSE.md)
