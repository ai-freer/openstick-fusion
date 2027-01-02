# OpenStick Fusion · Fusion3s

[English](README.md) · [使用与兼容性](docs/debian-13-migration.zh-CN.md) · [实测报告](reports/field-report.zh-CN.md) · [离线构建](docs/build.md) · [社区讨论 #106](https://github.com/OpenStick/OpenStick/issues/106)

**Fusion3s 把一根骁龙 410（MSM8916）随身 Wi-Fi 变成了独立运行 Debian 13.8 arm64 的小型服务器。** 样机在墙插供电下从原生 ext4 启动，通过 Wi-Fi 联网，无需连接电脑。

目前只验证了一台 UFI001C 兼容设备，配有 2 GiB RAM 和 32 GB eMMC，无 SIM 卡槽。

| Fusion3s | 当前配置与验证范围 |
|---|---|
| [Linux 6.18.71-ufi-fusion3s](kernel/fusion3s.config) | 164 个模块，保留 Wi-Fi、TUN 和双栈策略路由，默认 BBR 和 FQ |
| [原生根文件系统](rootfs/native/README.md) | p15 上的 ext4 直接挂载为 `/`，无需 loop。正常重启可按一次性请求返回 Fastboot |
| [RAM 工具](docs/build.md) | Diagnostics 通过 USB 串口报告状态，Rescue 只读导出存储。Fusion3s 的 18 项 QEMU 测试全部通过 |

在[虚拟盘对照测试](reports/field-report.zh-CN.md)中，原生 ext4 的写入量中位数比 loop 布局低 14.6%。该结果仅适用于这组合成负载，不能推算实机 eMMC 寿命。

**能下载什么？** 仓库提供内核配置、设备树、RAM 工具源码、启动模板和[测试数据](evidence/README.md)。没有可刷写镜像、完整服务器 initramfs、Debian 根文件系统、固件、校准数据或安装器。构建 Fusion3s 须显式指定 `--fusion3s`，CLI 默认仍为 Fusion2。

**上机前**请先读[恢复边界](docs/recovery.md)。没有自动回退，裸机恢复尚未验证。只读导出也会向主机暴露全部导出数据。请使用可信主机，关闭自动挂载，拒绝初始化、修复和格式化。没有独立恢复入口时请停在离线验证。

## 离线自检

在仓库根目录使用 Python 3.11+。启动保护和原生辅助程序测试还需 C11 编译器（`cc`）。以下命令无需设备，也不会启动 QEMU。

```sh
python3 -B tests/check.py
python3 -B tests/test_audit.py
python3 -B tests/test_boot_guard.py
python3 -B tests/test_native.py
python3 -B ram/test_reader.py
python3 -B ram/test_vm.py
python3 -B tools/audit.py
```

独立社区项目，源码可见。工具采用 MITNC-1.0（MIT + NO CLAUDE），板级 DTS 采用 GPL-2.0-only，原创文档采用 CC BY 4.0。[分组件许可](LICENSE.md) · [致谢](ACKNOWLEDGEMENTS.md) · [实验安全配置](SECURITY.md) · [审计](docs/audit.md) · [反馈](CONTRIBUTING.md)

## 更新记录

**2027-01-03 · USB 关机与日志留存** — 一台 Fusion3s 样机在 USB 串口无人接收时，状态服务已能在 1 秒内停止。另行构建的可选内核启用了 pstore Console，两次普通重启测试均未取回新的 Console 日志。[实测与局限](reports/field-report.zh-CN.md#更新记录)

**2026-12-27 · eMMC 启动保护**　Fusion3s 和原生 Fusion2 会短暂等待尚未出现的启动区只读属性，仍要求两个启动区在同一轮均为只读。更新后 4 次 USB 供电启动均通过检查，墙插启动记录来自更新前。[状态判读](docs/debian-13-migration.zh-CN.md#更新记录) · [验证结果](reports/field-report.zh-CN.md#更新记录) · [全部变更](CHANGELOG.md)
