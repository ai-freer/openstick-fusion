# Reading the evidence · 测试记录说明

These are allowlisted observations, not raw logs. Only kernel/build artifact checksums are published. Device identifiers, partition GUIDs, original disk digests, absolute times, service names and network details are omitted. No device serial number identifies the board in this repository.

| File | Scope |
|---|---|
| [hardware.json](hardware.json) | Selected 6.18 diagnostics fields and six read-only comparison windows. Byte offsets are relative to the named area. The owner supplied the 13-day observation. |
| [wall-samples.json](wall-samples.json) | Two samples from one wall-powered boot. Numeric fields only. |
| [vm.tsv](vm.tsv) | 18 QEMU cases on Fusion2. PASS for a negative case means that the expected refusal occurred. |
| [build.json](build.json) | SHA-256 and byte sizes of historical non-personal build outputs for comparison. No binaries included. |

`uptime` and `wifi_station_s` are seconds. `temp_max_mc` is the highest sensor reading at that instant in millidegrees Celsius. `mem_avail_kib` is Linux MemAvailable. `root_used_kib` and `root_physical_kib` measure the inner filesystem and outer sparse image respectively. Do not add them. `mmc_sectors_written` counts 512-byte sectors. `protected` counts partition-level read-only flags. `p14mnt` is 1 if mounted. Kernel log counters cover storage, Wi-Fi, faults and out-of-memory events. The Wi-Fi watchdog runs and failures are cumulative. Restart counters were available on 16 of 17 units.

两次采样来自同一次墙插启动。温度为当时最高传感器读数。内外层容量不能相加。服务计数、无线守护事件和内核错误均为采样时可见的累计值。负例通过代表保护逻辑按预期拒绝。13 天使用体验来自机主，采样点之间的可用性没有连续测量。

**VM cases.** DELIVERY boots the packed initramfs on QEMU virt. Rescue stops on a foreign DT, while Diagnostics reports it. 2G checks guest RAM. ONE and THREE use loop fixtures. WRONG, WRITABLE and BADBOOT exercise refusal paths. USB_ONE and USB_THREE add a virtual host that reads boundary markers and checks write protection. GOOD, PRIMARY, SECONDARY, MIXED, LAYOUT, BOUNDS and SMALL cover synthetic GPT geometry and corruption. USB_DIAG verifies the status frame and absence of a disk. No physical media are passed to these tests.

[Rebuild comparison · 独立复建核对](reproduction.md)

## Historical checks · 历史验证摘要

[checks.json](checks.json) records the original comparisons. It adds no new hardware run. The fields below explain which observations a reader can check against other public records.

| Environment | Observation | Limit |
|---|---|---|
| Debian VM, same 115-package test root | 6.12 lab and Fusion2 booted. Only Fusion2 passed both routing rules and exposed cpu.max. | Different from the 194-package candidate and the original Helio stable RAM control. The RAM suite does not rerun the Debian comparison. |
| One physical unit | The original 5.15 kernel captured the whole user area. Fusion2 checked six ranges. | Compare [offsets](hardware.json). No disk data or identifiers are public. No physical restore was attempted. |
| Separate radio trial | Association, DHCP, gateway and reconnection succeeded. | Used device-specific materials. Diagnostics queries TUN features and leaves Wi-Fi off. It does not test routing or radio operation. |
| Wall boot and later probes | [Two samples](wall-samples.json) cover 370 seconds between observations. The later probe counted fragments and checked HTTP reachability. | The probe counts come from a separate historical record. No service logs or media are published. |

The [field report](../reports/field-report.md) distinguishes the owner's experience from the sampled boot. The size of the old encrypted backup, boot transitions and radio events are historical observations. Offline checks verify consistency of published summaries. They cannot establish events on the original unit.

[历史摘要](checks.json) 区分 Debian 对照虚拟机、RAM 模拟、单机回读、独立无线试验及墙插启动。两次墙插采样相隔 370 秒。视频分片及 HTTP 状态来自另一次探测。压缩备份大小和系统切换等结论来自历史观察。未公开原始日志、画面或磁盘。离线测试只能核对公开记录的一致性，不能重现当时的硬件事件。

## Fusion3s

[Fusion3s](fusion3s.json) records the slim build and separate Debian overlay VM checks. Both RAM profiles use the same [18 case names and expected outcomes](vm.tsv). The full suite includes the default 15 cases. The NCM and WireGuard transfer results are virtual checks only.

[Native storage comparison](native-io.tsv) contains synthetic guest counters for matched capacities, two batches and five trials per layout per batch. Each run used a fresh copy, atomic state updates, replaceable cache and heartbeat writes, and persistent log records. The native6 control of a different size is excluded. See [interpretation and scope](../docs/fusion3s.md).

Fusion3s 的独立证据文件保留最终内核与 RAM 构建指纹、虚拟机结果和等容量合成 I/O 对照。原有硬件及墙插采样只描述 Fusion2。未收录生产日志、个人磁盘指纹或站点信息。
