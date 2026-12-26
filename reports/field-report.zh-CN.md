# Fusion3s 实测报告 · 骁龙 410 / Debian 13.8 arm64

[English](field-report.md) · [使用与兼容性](../docs/debian-13-migration.zh-CN.md) · [证据索引](../evidence/README.md)

**Fusion3s 在一台骁龙 410（MSM8916）随身 Wi-Fi 上独立启动了 Debian 13.8 arm64。** 样机使用 Linux `6.18.71-ufi-fusion3s`，直接挂载 p15 上的原生 ext4，无需 loop。

## 实机验证到哪一步？

样机为一台 UFI001C 兼容设备，配有 2 GiB RAM、32 GB eMMC，仅使用 Wi-Fi。

- **独立供电**　墙插启动无需连接电脑。检查时 systemd 为 `running`，失败单元为 0。该次测试早于 [12 月 27 日的更新](#更新记录)。
- **维护与回退**　Fusion3s 和原生 Fusion2 都能按一次性请求返回 Fastboot。原生 Fusion2 可临时启动同一份 p15，切换内核无法回滚数据。
- **尚未验证**　异常断电后自动恢复、长期可用率、裸机恢复及其他板型。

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

## 更新记录

**2026-12-27 · eMMC 启动保护**　更新后在同一台样机上用 USB 供电启动 4 次，均通过只读检查。尚未用新版复测墙插冷启动。

| 更新后的启动方式 | 次数 | 两个启动区同轮确认只读 |
|---|---:|---|
| 临时启动 Fusion3s | 2 | 均在第 1 轮通过 |
| 临时启动原生 Fusion2 | 1 | 第 2 轮通过，请求了 1 次 20 ms 等待 |
| 正常重启进入默认 Fusion3s | 1 | 第 1 轮通过 |

记录无法确定 Fusion2 启动时哪一侧属性迟到。更新前曾有一次启动停在 `board-8`，当时没有记录错误码。QEMU 中延迟提供只读属性能复现这一现象，实机当时的具体原因仍未知。

### 启动保护验证

[新版保护程序](../rootfs/native/README.md)只等待尚未出现的只读属性。查看 `STOP=board-8` 前的 `ROCHECK` 可区分超时、可写和读取异常。[QEMU 故障注入](../evidence/boot-guard.tsv)每版 20 项，含 1 项旧版对照。新版每版 5 项通过检查、14 项按预期停止。另在属性错峰出现时，两版各完成 1 次完整 Debian 虚拟机启动。这些测试与上文的 18 项 RAM 用例分开统计。
