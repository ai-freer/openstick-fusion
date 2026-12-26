# Recovery boundaries · 恢复边界

**[Fusion3s update](fusion3s.md)** · The native Fusion2 fallback shares the native root with Fusion3s. The older loop-based server boot does not match this layout. The trial below predates that migration. 原生回退内核与主内核共用数据，旧双层启动镜像不能单独恢复。

**Read-only export exposes all data to the host.** Use a trusted host with desktop automount disabled before connecting. Decline any prompt to initialize, repair or format a disk. A 32 GB label, a matching LED color or a USB product name alone cannot identify a device.

| Step | Verified on this unit | Boundary |
|---|---|---|
| Software Fastboot | Normal reboot into LK1ST and back | Depends on a working entry path |
| Reset button | Held across power-on, the unit enumerated as Qualcomm 9008 and answered a Sahara v2 query | Both attempts to press after power-on booted Debian. No EDL programmer loaded |
| Diagnostics | ARM64 PID 1, memory, eMMC geometry, partition checks, TUN and ACM | No Wi-Fi, network login, disk export or radio credentials |
| Rescue | One user area plus two read-only boot areas, six physical comparison windows | No restore writer. The boot areas are separate from GPT partitions. No RPMB backup |
| Restore | Decryption, ordinary files, blank virtual disk, read-only filesystem checks and ARM64 userspace probes | No physical write-back or recovered hardware boot |

1. The board profile in [board.h](../ram/board.h) is specific to one layout. Rescue checks the DT string, media type, capacity, sector size and read-only state. It does **not** verify identity by serial or validate GPT before export. Diagnostics checks GPT and four expected partition ranges separately. Never relax a guard on an unfamiliar disk.
2. Rescue uses block read-only flags and the MMC driver's runtime force_ro, sets each LUN read-only before attaching a backing device, checks the state again and then binds USB. Two boot nodes are exposed only if both are present and read-only. If neither exists only the user area is offered. A single boot node stops export.
3. Save each medium separately, identify it by role and geometry and compare hashes after decryption. Verify backup copies independently. Virtual USB write-denial checks use synthetic storage only. Never test write protection by writing to the original disk.
4. A temporary boot can still write storage if its init or command line permits it. A different community template points directly to p14 with write access. Neither RAM tool boots a Debian root. The Fusion2 trial server had a writable nested filesystem and a different shutdown procedure.
5. The trial returned to the old OS before the default boot change. Retaining p14 cannot repair a broken p12 automatically. The physical system could restart on poweroff while power remained connected. Confirm clean shutdown and the actual mode before unplugging.

## 给准备复现的读者

只读导出依然会让主机看到全部数据。在可信主机上提前关闭桌面自动挂载。系统询问初始化或修复时拒绝。不要根据盘号猜测启动区，更不能把两个启动区拼在用户区末尾。

本例的物理按键只验证到 EDL 枚举和信息查询。若旧系统不能启动，软件 Fastboot 入口也可能不可用。Mac 能解密并在虚拟盘检查数据，不保证裸机可恢复。没有确认过的独立写回路径时，建议停在离线测试。

试运行成功退出依靠正常卸载内层、释放 loop、卸载外层。当时切换默认启动后，旧 p14 依旧存在，但没有自动切换功能。USB 供电时执行 poweroff 曾出现自动重启。不要在系统仍有写入时直接拔电。

## Interpreting failures · 故障判读

A GPT failure can mean the layout differs from this one-board profile. It is insufficient evidence of corruption. Rescue deliberately checks read-only media independently of GPT completeness. A missing USB device can indicate that a guard stopped startup before binding. Never weaken checks to force enumeration.

GPT 失败可能表示布局不在本板型范围内，不能据此修盘。Rescue 可在 GPT 不完整时检查并只读导出。看不到 USB 设备可能是绑定前保护条件未通过。不要为强行识别设备而削弱检查。
