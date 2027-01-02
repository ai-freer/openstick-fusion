# Native13 · BootOnce source notes

**For source review only.** These non-executable templates describe a machine-specific, writable server boot. They are incomplete by design. Do not run them on a workstation or copy them to a device. The kernel and RAM builds do not execute or install them.

- [init.in](init.in) expects the matching kernel, a private board and disk identity check, an exact filesystem geometry and a private root identifier. The [guard](guard.c) runs before the private identity block. That block must still select the verified medium and protect the other partitions. The template stops without the required private substitutions.
- An ext4 journal needing replay can write during the first restricted mount. The unmounted volume is locked read-only for the offline filesystem check. A second mount with journal loading disabled checks the OS, module indexes and policy. Only after those checks does the normal read-write root start.
- [run-fusionvolatile.mount](run-fusionvolatile.mount) is a bounded tmpfs unit. Applications must choose this location for expendable files. Persistent state belongs elsewhere.
- [arm-bootloader.in](arm-bootloader.in) records a root-only, volatile request. [shutdown.in](shutdown.in) unmounts the old root and checks the marker and helper before consuming the request. [restart.c](restart.c) uses one fixed reboot target. [tx.c](tx.c) relays exit status. The RAM Diagnostics host reader does not implement the server status protocol.

## eMMC boot areas · 启动区保护

The two native server profiles check the sysfs `ro` attributes of boot0 and boot1 before mounting the root. The guard retries only an initial open returning `ENOENT` for an attribute it has never observed. Each retry checks both attributes again. The pair shares 100 requested sleeps of 20 ms, up to 101 checks. Scheduling and I/O affect elapsed time. Both reads must return exactly `1\n` in the same round. A writable value, disappearance after readiness, malformed data, another error or timeout stops the boot. The guard never changes write protection. This is a startup check only.

`ROCHECK` reports the final round and both observed states. On failure the template repeats the diagnostic before `STOP=board-8`. A later successful round does not identify which attribute arrived late. Do not bypass the guard to force startup.

两版均在挂载根分区前检查 boot0 和 boot1。只有从未就绪的属性在打开时返回 `ENOENT` 才能等待。每隔约 20 ms 重查两侧，合计最多等待 100 次。两者必须在同一轮精确返回 `1\n`。发现可写、就绪后消失、格式异常、其他错误或超时，立即停止启动。程序不会更改写保护，也不持续监测运行期状态。失败时请先查看 `STOP=board-8` 前的 `ROCHECK`。

Run `python3 -B tests/test_boot_guard.py` at the repository root with a host C11 compiler (`cc`). This compiles the production check with synthetic system calls. It does not access a device. [Recorded QEMU cases](../../evidence/boot-guard.tsv) · [实测报告](../../reports/field-report.zh-CN.md)

The template markers `@VERSION@`, `@IDENTITY@` and `@UUID@` must stay unresolved in this repository. No private substitution files, packaged checking tools, Debian image or physical partition writer are included. See [Fusion3s](../../docs/fusion3s.md).

**仅供源码审阅。** 这些模板用于可写的原生根系统，不能直接运行。设备身份核验、分区保护与文件系统标识由本机独立提供。日志回放阶段可能写盘，不能当作只读救援。一次性返回维护入口依赖正常关机和引导器支持。启动失败时没有自动切换系统的保证。

## Update log · 更新记录

### 2027-01-03 · USB status reporting / USB 状态报告

[tx.c](tx.c) builds two freestanding Linux AArch64 programs. The default reporter reads up to 256 bytes from a pipe and writes once to the gadget tty. With `-DCLOSE_ONLY`, it closes inherited FD 3 without sending data. A status process can use the latter on termination by replacing itself with the helper while FD 3 is open. The helper must be the last owner. In the tested sender, a nonempty `TIOCOUTQ` suppressed duplicate status writes while input processing continued.

The programs arm a repeating 200 ms alarm before explicit close. On this driver, a caught signal interrupts the final FIFO drain. An interrupted or partial write can lose status data. The alarm does not bound input or open. Setup failure returns status 1 after the close attempt. Timing and delivery remain best effort. Keep storage checks and unmounts independent of the status channel. The field test used a service-side helper and an updated RAM copy of the shutdown reporter. No service credentials, live sender or installation hook are included.

同一源码可构建两个独立的 Linux AArch64 程序。默认程序从管道读取最多 256 字节，向设备串口发送一次。使用 `-DCLOSE_ONLY` 编译时，只关闭继承的 FD 3。状态程序退出时可保留 FD 3 并用 exec 切换到关闭助手，须确保它是最后一个持有者。实测发送端在 `TIOCOUTQ` 非空时跳过重复发送，仍继续处理输入。

显式关闭前设置每 200 毫秒一次的定时信号，可打断该驱动的发送队列等待。该信号不限制读取输入和打开设备的耗时。设置失败时，助手尝试关闭后返回 1。部分写入或中断可能丢失状态消息，不能保证严格时限或送达。磁盘检查与卸载独立执行。实机更新了服务侧助手和关机报告程序的内存副本。仓库不包含凭据、现网发送脚本或安装钩子。
