# Fusion3s 实测报告 · 骁龙 410 / Debian 13.8 arm64

[English](field-report.md) · [使用与兼容性](../docs/debian-13-migration.zh-CN.md) · [证据索引](../evidence/README.md)

**2026-12-27 · 实机 1 台。** 一台 UFI001C 兼容设备（MSM8916，2 GiB RAM，32 GB eMMC，仅 Wi-Fi）已默认运行 `6.18.71-ufi-fusion3s`。计划换电源后，设备用墙插供电独立启动，p15 原生 ext4 直接作为根文件系统。检查时 systemd 为 `running`，失败单元为 0。

## 实机验证到哪一步？

- **启动与维护**　Fusion3s 和适配原生根的 Fusion2 均能启动同一份 p15，并按一次性请求返回 Fastboot。切换内核不能回滚数据。
- **启动中断**　换电源期间另有一次启动在挂载根之前被保护检查拦下。尚未验证异常掉电自动恢复、裸机写回或其他板型。没有足够的长期观测数据来估算可用率。

## 启动时序更新 · 2026-12-27

此前的中断发生在 `board-8`。旧程序只检查一次两个 eMMC 启动区的只读属性，没有保存错误码。在 QEMU 中让属性延迟出现能复现中断，原故障的具体原因仍无法确定。

[更新启动保护程序](../rootfs/native/README.md)后，实机使用 USB 供电，依次临时启动 Fusion3s、Fusion2、Fusion3s，再正常重启进入默认的 Fusion3s。四次检查分别在第 **1、2、1、1** 轮通过。Fusion2 请求了一次 20 ms 等待，记录无法区分哪一侧迟到。两版都验证了按请求返回 Fastboot。Fusion2 保留为临时回退入口。上文的墙插启动发生在更新前，本轮未复测墙插冷启动、异常断电或长期运行。

[QEMU 故障注入](../evidence/boot-guard.tsv)每版 20 项，分别含 1 项旧版对照。两版还各完成一次启动区属性错峰出现的完整 Debian 启动。这些验证与 RAM 工具测试分开统计。

## 离线验证

| 环境 | Fusion3s 结果 |
|---|---|
| [内核复建](../evidence/fusion3s.json) | Image（12,312,584 字节）、DTB、配置、模块索引和 164 个模块内容一致。模块归档时间戳有差异 |
| [QEMU RAM 测试](../docs/build.md) | 18/18，含 Rescue 8 项和 Diagnostics 10 项，覆盖虚拟 USB 和预期拒绝 |
| [Debian VM](../evidence/fusion3s.json) | 双栈策略路由通过，`cpu.max` 可见，CAKE 可启用。WireGuard 和虚拟 USB NCM 各传输 1 MiB，未测实机吞吐 |

## 原生 ext4 能减少多少写入？

在等容量虚拟盘上，两种布局使用相同缓存策略、`noatime` 和有序日志模式。每种布局两批各 5 轮，统计包含挂载和卸载。下表为[全部 20 轮](../evidence/native-io.tsv)的分组中位数。

| 布局 | 写入量 | 完成写入次数 | flush 次数 |
|---|---:|---:|---:|
| 双层 ext4 + loop | 3,380 KiB | 436 | 222 |
| 原生 ext4 | 2,888 KiB | 234 | 170 |

**这组合成负载的块设备写入量减少约 14.6%。** 实机日均写入量和 eMMC 寿命仍需另测。

[历史报告](https://github.com/ai-freer/openstick-fusion/blob/71fd0bbc8cd07dfc5364b427b29d6363202b3d99/reports/field-report.zh-CN.md)中的 13 天使用反馈、两次墙插采样和六处存储回读均属于 Fusion2。
