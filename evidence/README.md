# Fusion3s · Evidence / 验证依据

| Source / 来源 | Scope / 范围 |
|---|---|
| [Field report](../reports/field-report.md) · [实测报告](../reports/field-report.zh-CN.md) | One stick, USB power after the guard update and wall power before it / 单台实机，更新后为 USB 供电，墙插记录来自更新前 |
| [fusion3s.json](fusion3s.json) | Build sizes and SHA-256, RAM test counts, separate Debian VM results / 构建指纹、RAM 用例数和 Debian 虚拟机结果 |
| [boot-guard.tsv](boot-guard.tsv) | 20 synthetic QEMU scenarios per profile, including the previous guard / 每版 20 项启动保护场景，含旧版对照 |
| [native-io.tsv](native-io.tsv) | 20 synthetic guest runs, 10 per layout / 等容量虚拟盘，每种布局 10 轮 |

The [native guard](../rootfs/native/README.md) table combines both profiles where outcomes matched. Round numbers are observations, not timing guarantees. The previous guard did not report a round or per-area states. Each run ends at the guard. The separate full Debian boots are described in the [field report](../reports/field-report.md).

启动保护表合并了两版结果相同的场景。轮次是本次模拟观测值。旧版没有轮次和分区诊断，用短横线表示。表中测试止于保护检查，完整 Debian 启动另见[实测报告](../reports/field-report.zh-CN.md)。

The I/O workload uses fresh disk copies, atomic state updates, replaceable cache, heartbeat writes and persistent logs. Counters include mount and unmount. They measure guest block I/O. No physical wear or lifetime measurement was made.

合成 I/O 测试每轮使用新磁盘副本，写入状态、可重建缓存、心跳和持久日志。计数包含挂载与卸载。结果仅适用于虚拟机块设备，未测量实机磨损或寿命。

The [18 RAM case names](vm.tsv) are shared across profiles. The rows in that file record Fusion2. Fusion3s counts are in [fusion3s.json](fusion3s.json). Expected refusals count as passes. The 15 default cases are included in the full 18. [Build and test guide](../docs/build.md) · [Rebuild results / 复建结果](reproduction.md)

两版共用 18 项 RAM 用例。用例表记录 Fusion2，Fusion3s 结果见独立 JSON。负例按预期拒绝即通过，完整 18 项包含默认的 15 项。

## Fusion2 archive / 历史数据

[Hardware](hardware.json) · [Wall-power samples](wall-samples.json) · [Checks](checks.json) · [Build](build.json) · [Field definitions / 字段说明](https://github.com/ai-freer/openstick-fusion/blob/71fd0bbc8cd07dfc5364b427b29d6363202b3d99/evidence/README.md)

The owner’s 13-day observation and two samples 370 seconds apart describe Fusion2 only. No raw logs, identifiers or personal disk digests are included. 机主反馈的 13 天和相隔 370 秒的两次采样均属于 Fusion2。未收录原始日志、设备身份或私人磁盘指纹。
