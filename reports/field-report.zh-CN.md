# Fusion3s 实测报告 · 骁龙 410 / Debian 13.8 arm64

[English](field-report.md) · [使用与兼容性](../docs/debian-13-migration.zh-CN.md) · [证据索引](../evidence/README.md)

**2026-12-27 · 新版启动保护在一台设备上通过 4 次 USB 供电启动检查。** 样机为 UFI001C 兼容板（MSM8916，2 GiB RAM，32 GB eMMC，仅 Wi-Fi）。默认内核为 `6.18.71-ufi-fusion3s`。原生 Fusion2 临时回退时也使用 p15 上的同一份 ext4 根，切换内核无法回滚数据。

## 实机验证到哪一步？

| 更新后的启动方式 | 次数 | 两个启动区同轮确认只读 |
|---|---:|---|
| 临时启动 Fusion3s | 2 | 均在第 1 轮通过 |
| 临时启动原生 Fusion2 | 1 | 第 2 轮通过，请求了 1 次 20 ms 等待 |
| 正常重启进入默认 Fusion3s | 1 | 第 1 轮通过 |

两版均能按一次性请求返回 Fastboot。记录无法确定 Fusion2 启动时哪一侧属性迟到。新版尚未复测墙插冷启动，也未验证异常断电自动恢复、长期可用率、裸机恢复或其他板型。

**更新前的记录**　单独墙插启动成功，检查时 systemd 为 `running`，失败单元为 0。换电源期间另一次启动停在 `board-8`。旧程序没有保存错误码。QEMU 中延迟提供只读属性能复现此现象，实机当时的具体原因仍未知。

## 启动保护验证

[新版保护程序](../rootfs/native/README.md)只等待尚未出现的只读属性。查看 `STOP=board-8` 前的 `ROCHECK` 可区分超时、可写和读取异常。[QEMU 故障注入](../evidence/boot-guard.tsv)每版 20 项，含 1 项旧版对照。新版每版 5 项通过检查、14 项按预期停止。另在属性错峰出现时，两版各完成 1 次完整 Debian 虚拟机启动。下表中的 RAM 用例单独统计。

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
