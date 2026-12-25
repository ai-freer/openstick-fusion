# 一根骁龙 410 随身 Wi-Fi 如何独立启动 Debian 13

**一台 UFI001C 兼容扩容板上的 Linux 6.18 迁移、无网诊断与只读救援**

[Read in English](debian-13-migration.md) · OpenStick Fusion contributors · 2026-12-25 · [OpenStick 社区案例 #106](https://github.com/OpenStick/OpenStick/issues/106) · [实验版本 5a9713f](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/README_CN.md)

最后一次开机，我们把棒子从 Mac 上拔下来，接到墙上的 USB 电源。之前，即使启动分区里的东西不能用，电脑也可以在设备进入 Fastboot 后送入一个临时内核。换到墙上，棒子只能靠自己找到根文件系统，连上 Wi-Fi，再把服务拉起来。

第一次留下采样记录时，系统已启动 712 秒，Wi-Fi 已关联 703 秒。17 个受观察的服务单元全部处于活动状态。还有一个数字没那么好看，视频服务累计超时一次。我们保留了这个计数。

这篇文章讲的是我们怎样走到这次冷启动。对另一块无屏板，最有用的经验可能是更早的一个决定。**在换掉默认内核之前，先让设备能在 Wi-Fi 失效时告诉你，它启动到了哪一步。**

> **适用范围与风险**　这是一台机器的工程记录。分区编号、启动地址和介质容量只描述这台样机。我们没有验证实体裸机写回。没有独立恢复入口时，请止步于文末的离线验证。只读导出仍会向主机暴露完整数据，须使用可信主机、关闭自动挂载、拒绝初始化和修复提示。[恢复边界](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/docs/recovery.md)

## 1. 先把这块板说清楚

| 项目 | 样机记录 |
|---|---|
| 芯片与引导器 | Qualcomm Snapdragon 410（MSM8916），四核 Cortex-A53，ARM64，LK1ST |
| 板型 | 设备树标识 `thwc,ufi001c`，未核实 PCB 丝印，无 SIM 卡槽 |
| RAM | 设备树报告 2,048 MiB，Diagnostics 读取的 Linux MemTotal 为 2,025,456 KiB |
| eMMC | 用户区 61,071,360 个 512 字节扇区，共 31,268,536,320 字节，另有两个各 4 MiB 的硬件启动区 |
| 迁移前 | Debian 11.2，Linux 5.15.0-handsomekernel+ |
| 迁移后 | Debian 13.8 arm64，Linux 6.18.71-ufi-fusion2，独立供电，Wi-Fi 联网 |

“2+32”只说了标称容量。这里的 2 GiB 是设备树描述的内存，Linux 可用来管理的总量另有读数。两个标着 32 GB 的设备也可能报告不同的扇区数。更容易误解的是 compatible 字符串。它来自本次加载的设备树，无法单独证明 PCB 版本、按键接线或分区布局。[样机记录](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/evidence/hardware.json) · [单板布局](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/ram/board.h)

这个限制影响了我们后面每个选择。比如，在我们的环境中，另一种 GPT 表项数量就可能让诊断程序报告失败。如果别人的板子出现这样的结果，应先比较几何参数和工具支持范围，不能凭一个 FAIL 就决定修复分区表。

## 2. 一份能读出的备份，离真正恢复还有多远

我们先在旧 Debian 正常运行时，用软件重启进入 Fastboot，核对分区大小，再回到旧系统。随后检查按键能否在系统起不来时提供同样的入口。

| 试验 | 实际观察 | 仍然未知 |
|---|---|---|
| 上电后立即按复位键，两次 | 两次都进了 Debian | 是否有可靠的物理 Fastboot 组合 |
| 先按住复位键再供电 | 枚举为 Qualcomm 9008，Sahara v2 芯片信息查询成功 | EDL 能否访问存储，未加载 programmer |
| 把备份还原到普通文件和空白虚拟盘 | 散列、GPT、启动分区与只读文件系统检查通过，选取的 ARM64 程序可运行 | 写回实体介质后能否重新启动 |

完整冷备用的是**旧 5.15 内核**和 RAM Rescue。主机分别保存了 eMMC 用户区、boot0 和 boot1。后两者是独立的硬件区域，不能追加到用户区文件末尾。此次也没有备份 RPMB。

第二台隔离虚拟机第一次挂载还原出的 ext4 时失败了。原因在辅助内核，它缺少 CRC32C 模块。补上后，p14 和 p15 都能以 `ro,noload` 挂载。这个故障改变了我们的判读顺序。遇到挂载错误，先核对副本散列和验证环境的文件系统能力，保留原件，避免动手修一个可能完好的文件系统。

后来用 6.18 Rescue 复测时，我们比对了主、备 GPT 所在的两个窗口，p11、p12，以及 boot0、boot1。六处都与冷备吻合。用户区内的四个窗口合计 68,191,744 字节，约占用户区的 0.218%。两个启动区另算。这个比例解释了为什么文中一直把第二次称为**抽查**。[六处偏移与长度](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/evidence/hardware.json)

## 3. 没有网络时，怎样知道内核走到了哪里

我们把两个小型 ARM64 程序分别做成 RAM 启动环境中的 PID 1。两者都不提供登录 shell。主机能从 USB 看到什么，取决于启动的是哪一个环境。

| 环境 | 主机能看到什么 | 适合回答的问题 |
|---|---|---|
| [Diagnostics](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/ram/diagnostics.c) | USB ACM 串口报告，不提供磁盘 | 内核是否进入用户空间？内存、TUN、eMMC 和两端 GPT 的检查停在哪一步？ |
| [Rescue](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/ram/rescue.c) | 符合保护条件的只读存储和状态串口 | 能否把用户区和硬件启动区分别读出来？ |
| 日常服务器 | 由专用 initramfs 挂载 Debian 根，随后启动网络和服务 | 不接电脑，是否能完成冷启动？ |

Diagnostics 检查主备 GPT 的校验和及配对关系，再核对 p11、p12、p14、p15 的预期范围。Rescue 允许在 GPT 受损时尝试只读导出，因此不把“GPT 完整”作为导出的先决条件。它检查介质类型、容量和扇区大小，给用户区设置运行时只读状态，再逐个确认 USB 逻辑单元只读，最后才绑定 USB 控制器。

两个启动区都在且均只读时，可以导出三个区域。两者都没有出现时，只提供用户区。只出现一个时，程序停止导出。若主机没有枚举出 Rescue 设备，程序可能已在绑定前停止。不要为了让磁盘出现就删掉保护条件。

### 串口有输出，下一步看什么

一个容易漏掉的状态是 `WAIT_MMC`。它已经是格式完整的报告，存储检查却仍在等待。默认读取器退出 0 只表示收到了兼容帧。我们在[主机读取器](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/ram/read_status.py)里另设了 `--strict`。

| 观察 | 应如何判读 |
|---|---|
| `WAIT_MMC` | 严格模式在总计 24 秒内等后续帧，超时返回 1 |
| `NO_MMC`、`RO_FAILED` 或 `SIZE_MISMATCH` | 严格模式返回 3。保留故障信息，先查介质和板型 |
| `READ_ONLY` | 还要看 GPT、布局、启动区和其余必需字段。整组符合样机条件才返回 0 |

即使严格检查通过，也只能说明本次报告与预期相符。USB 串口身份、真实硬件身份和裸机恢复能力仍需分别验证。

## 4. 两个内核都能创建 TUN，为什么只有一个能用策略路由

把网络服务放上去之前，我们在 QEMU 里给两套内核提供同一份 Debian 13.8 测试根。两边的 systemd、udev 都正常，TUN 也都能创建。直到在独立网络命名空间内为另一张路由表添加规则，差异才出现。

| Debian VM 测试 | 6.12.112-ufi-lab | 6.18.71-ufi-fusion2 |
|---|---:|---:|
| 配套模块数 | 256 | 262 |
| systemd、udev 和 TUN 创建 | 通过 | 通过 |
| IPv4 与 IPv6 策略路由 | 两项均失败 | 两项均通过 |
| 服务 cgroup 的 `cpu.max` | 未暴露 | 可见 |

第一版 6.18 也遇到了同样的路由问题。后来我们补齐了 `CONFIG_IP_MULTIPLE_TABLES`、`CONFIG_IPV6_MULTIPLE_TABLES`、`CONFIG_FIB_RULES`，同时补上 `CONFIG_CFS_BANDWIDTH` 和所需的 legacy iptables 模块。第二轮才有上表中的结果。这个对照只适用于这两份具体配置。[配置文件](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/kernel/fusion.config) · [对照记录](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/evidence/checks.json)

因此我们现在把网络验证分成三层。RAM 诊断查询 TUN 特性，Debian VM 实际创建和删除 TUN 并检查路由规则，最后在实机上用另外的 RAM 环境测试无线关联、DHCP 和断线重连。前一层通过，不能省掉后一层。

还有两个容易混淆的数字。上述 Debian VM 测试根有 115 个包，公开的 [194 项包清单](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/rootfs/packages.tsv)来自后续候选系统。另一个名为 `6.12.112-ufi-stable` 的内核用于原 Helio RAM 对照，和表里的 `-ufi-lab` 用途不同。

## 5. 把新系统放在文件里，先验证能退出

这台设备的旧 Debian 根在 p14。我们让 p15 上的一个 6 GiB 稀疏文件承载新的 ext4 根，通过 loop 设备挂载。试运行时 p14 没有挂载。下面是**切换默认启动之后**的关系，分区编号仅适用于这台设备。

```text
LK1ST
  └─ p12   Android boot image
       ├─ Linux Image + DTB
       └─ server initramfs
            └─ p15   ext4
                 └─ 6 GiB sparse file
                      └─ loop → ext4 → / → Debian 13.8 → systemd

p14   Debian 11.2   [unmounted]
```

这个结构给了我们一次验证退出路径的机会。试运行结束时，先卸载内层根，再释放 loop，最后卸载外层 p15。设备随后实际回到 Debian 11。确认这一点之后，我们才备份并更改 p12，回读整个 64 MiB 启动分区。

**试运行能退回去，和默认启动失败能自动切回去，是两个问题。** p14 仍在，但如果 p12 损坏，旧系统不会自己启动。新服务器把 p1 至 p14 标记为分区级只读，p15 依然可写。内外两层的剩余空间不能相加，外层还要容纳稀疏文件后续增长。

服务器的 initramfs 依赖样机自身的分区及文件系统标识，未随项目提供。Diagnostics 与 Rescue 都不能替代它。也不要把内层 ext4 文件直接写到 p15。[启动与存储设计](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/rootfs/README.md)

## 6. 连上 Wi-Fi 之后，服务为什么仍然失败

我们沿用 Helio 的 Wi-Fi-only 设备树和 WCN3620 接收检查，保留 WCNSS，关闭不需要的蜂窝路径。GPIO 编号沿用上游。另从 lkiuyu 的 ImmortalWrt 补丁 995 中选取两个组播过滤改动。没有逐项做 A/B 测试，无法把后来的稳定性归功于某一个改动。[来源与取舍](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/ACKNOWLEDGEMENTS.md)

实机无线测试使用本机固件和校准数据，完成了扫描、2.4 GHz WPA2 关联、DHCP、网关访问和主动断开重连。到了完整系统里，部分服务仍会偶发启动失败。它们尝试绑定的地址还没分配好。我们为依赖特定地址的监听进程加上有时限的等待，再检查这些服务能否自行恢复。

墙插冷启动留下了同一次开机的两个采样点。

| 指标 | 启动后 11 分 52 秒 | 启动后 18 分 02 秒 |
|---|---:|---:|
| 活动单元 | 17/17 | 17/17 |
| 16 项有计数的服务累计重启 | 0 | 0 |
| Wi-Fi 关联时间 | 703 秒 | 1,073 秒 |
| 信号 | −51 dBm | −51 dBm |
| 当时最高传感器读数 | 52 °C | 48 °C |
| 可用内存 | 1,736,700 KiB | 1,741,220 KiB |
| 视频服务累计超时 | 1 | 1 |

两次采样相距 370 秒，关联时间也增长了 370 秒。超时计数没有增加。早期读取超时后重试成功，后续独立探测在两路视频流中分别数到 189 和 218 个有效分片，没有保存画面。另一个外设返回 HTTP 405，我们只把它记作链路可达。

机主反馈改造后日常使用稳定 **13 天**。只有上面的两个时间点留下了这组仪表数据，无法据此计算连续运行时长或可用率。[墙插采样](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/evidence/wall-samples.json) · [独立探测摘要](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/evidence/checks.json)

## 7. 没有同款板子，也能复核哪些结果

在[公开快照](https://github.com/ai-freer/openstick-fusion/tree/5a9713f58d2374f46717bfa6dd0e0b332fa5a426)的干净目录中，用 Python 3.11 或更新版本运行以下检查。串口测试需要支持伪终端的系统。无需接入任何设备。

```sh
python3 -B tests/check.py
python3 -B tests/test_audit.py
python3 -B ram/test_reader.py
python3 -B ram/test_vm.py
python3 -B tools/audit.py
```

以上命令检查文件、历史记录的一致性、隐私规则、串口判定和 VM 用例选择。**它们不会启动完整的 18 项 VM 测试。** 后者需要按[离线构建说明](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/docs/build.md)准备内核、DTB、配套模块与两份 RAM 镜像。内核构建用 ARM64 Linux，完整 VM 组在 Apple Silicon macOS 的 QEMU/HVF 上验证。

带虚拟 USB 的完整矩阵应报告 `SUMMARY passed=18/18 rescue=8/8 diagnostics=10/10`。其中三项是 USB 用例，默认的 15 项已包含在 18 项里。Rescue 的交付镜像在虚拟异板上按预期停止，成功导出由合成介质测试。虚拟主机读取首尾标记并确认读写打开请求被拒绝。它没有向真实介质发送写入。[用例表](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/evidence/vm.tsv)

在我们这套环境中，重编的内核、DTB、配置、262 个模块和两份 RAM 镜像逐一比对一致。模块归档的时间戳不同，整个压缩包的散列也不同。[复建记录](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/evidence/reproduction.md) · [产物指纹](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/evidence/build.json)

这仍是[实验内核](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/SECURITY.md)。模块签名等加固选项未开启。尚未独立核验上游内核包的 OpenPGP 签名。公开材料不含服务器根文件系统、专有固件或可刷写镜像。

## 8. 下一块板，最希望知道什么

如果你已经有另一台扩容 MSM8916 的运行记录，最有帮助的是三个观察。

1. **内存。** PCB 标记是否可确认？引导器传给内核的内存段合计多少，Linux 的 MemTotal 又是多少？
2. **恢复。** 不依赖正在运行的操作系统时，实际到过哪个维护阶段？请分开记录枚举、查询、读取存储和已验证的恢复。
3. **无线。** 使用设备自己的校准数据，独立供电后能否关联、获得地址，并在断线后重新连接？

已有的失败记录同样有用。请不要为回答问题给工作中的设备刷机。按[反馈模板](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/CONTRIBUTING.md)提供脱敏计数、板型依据、版本与失败阶段即可。请勿上传原始日志、整盘、网络标识、密钥或无线校准数据。欢迎在[社区讨论 #106](https://github.com/OpenStick/OpenStick/issues/106)补充观察。

感谢 [OpenStick](https://github.com/OpenStick/OpenStick)、[Helio7777/linux-ufi](https://github.com/Helio7777/linux-ufi)、[lkiuyu/immortalwrt](https://github.com/lkiuyu/immortalwrt)、MSM8916 主线社区、Debian 与 postmarketOS 的工作。本文由 OpenStick Fusion contributors 撰写，按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 授权。转载请注明作者、出处及修改。项目工具采用 MITNC-1.0，板级 DTS 采用 GPL-2.0-only，详见[分组件许可](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/LICENSE.md)。
