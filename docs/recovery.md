# Recovery boundaries · 恢复边界

**[Fusion3s](fusion3s.md)** can request Fastboot on a clean reboot. A failed boot may prevent the request. Native Fusion2 shares p15 and cannot undo data changes. The older loop image expects a different root. Keep boot and root backups paired. [Current hardware observations](../reports/field-report.md)

Fusion3s 的一次性 Fastboot 请求依赖正常重启。原生回退内核共用 p15，无法回滚数据。旧版 loop 启动镜像不能单独恢复。[当前实测](../reports/field-report.zh-CN.md)

**Read-only export exposes all data to the host.** Use a trusted host with desktop automount disabled before connecting. Decline any prompt to initialize, repair or format a disk. A 32 GB label, a matching LED color or a USB product name alone cannot identify a device.

| Earlier Fusion2 checks / 历史验证 | Verified on this unit | Boundary |
|---|---|---|
| Software Fastboot | Normal reboot into LK1ST and back | Depends on a working entry path |
| Reset button | Held across power-on, the unit enumerated as Qualcomm 9008 and answered a Sahara v2 query | Both attempts to press after power-on booted Debian. No EDL programmer loaded |
| Diagnostics | ARM64 PID 1, memory, eMMC geometry, partition checks, TUN and ACM | No Wi-Fi, network login, disk export or radio credentials |
| Rescue | One user area plus two read-only boot areas, six physical comparison windows | No restore writer. The boot areas are separate from GPT partitions. No RPMB backup |
| Restore | Decryption, ordinary files, blank virtual disk, read-only filesystem checks and ARM64 userspace probes | No physical write-back or recovered hardware boot |

1. The board profile in [board.h](../ram/board.h) is specific to one layout. Rescue checks the DT string, media type, capacity, sector size and read-only state. It does **not** verify identity by serial or validate GPT before export. Diagnostics checks GPT and four expected partition ranges separately. Never relax a guard on an unfamiliar disk.
2. Rescue uses block read-only flags and the MMC driver's runtime force_ro, sets each LUN read-only before attaching a backing device, checks the state again and then binds USB. Two boot nodes are exposed only if both are present and read-only. If neither exists only the user area is offered. A single boot node stops export.
3. Save each medium separately, identify it by role and geometry and compare hashes after decryption. Verify backup copies independently. Virtual USB write-denial checks use synthetic storage only. Never test write protection by writing to the original disk.
4. A temporary boot can still write storage if its init or command line permits it. The native server can write p15 during ext4 journal replay. Neither RAM tool boots a Debian root.
5. Retaining p14 cannot repair a broken p12 automatically. The physical system could restart on poweroff while power remained connected. Confirm clean shutdown and the actual mode before unplugging.

## 给准备复现的读者

只读导出依然会让主机看到全部数据。在可信主机上提前关闭桌面自动挂载。系统询问初始化或修复时拒绝。不要根据盘号猜测启动区，更不能把两个启动区拼在用户区末尾。

本例的物理按键只验证到 EDL 枚举和信息查询。若系统不能启动，软件 Fastboot 入口也可能不可用。Mac 能解密并在虚拟盘检查数据，不保证裸机可恢复。没有确认过的独立写回路径时，建议停在离线测试。

服务器启动时回放 ext4 日志可能写入 p15。保留旧 p14 也不能自动恢复系统。USB 供电时执行 poweroff 曾出现自动重启。不要在系统仍有写入时直接拔电。

## Interpreting failures · 故障判读

On Fusion3s and native Fusion2, `STOP=board-8` means the eMMC boot-area read-only check failed before root mount. Inspect the preceding `ROCHECK` line in the [updated guard](../rootfs/native/README.md). A timeout alone does not prove that either area was writable. [Status meanings](debian-13-migration.md)

原生服务器出现 `STOP=board-8` 时，请看前一行 `ROCHECK`。超时表示未能确认只读状态，不能据此认定启动区可写或 GPT 损坏。[状态判读](debian-13-migration.zh-CN.md)

A GPT failure can mean the layout differs from this one-board profile. It is insufficient evidence of corruption. Rescue deliberately checks read-only media independently of GPT completeness. A missing USB device can indicate that a guard stopped startup before binding. Never weaken checks to force enumeration.

GPT 失败可能表示布局不在本板型范围内，不能据此修盘。Rescue 可在 GPT 不完整时检查并只读导出。看不到 USB 设备可能是绑定前保护条件未通过。不要为强行识别设备而削弱检查。
