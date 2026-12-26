# Native13 · BootOnce source notes

**For source review only.** These non-executable templates describe a machine-specific, writable server boot. They are incomplete by design. Do not run them on a workstation or copy them to a device. The kernel and RAM builds do not execute or install them.

- [init.in](init.in) expects the matching kernel, a private board and disk identity check, an exact filesystem geometry and a private root identifier. The missing identity block must invoke the [guard](guard.c), select the verified medium and protect the other partitions. The template stops without the required private substitutions.
- An ext4 journal needing replay can write during the first restricted mount. The unmounted volume is locked read-only for the offline filesystem check. A second mount with journal loading disabled checks the OS, module indexes and policy. Only after those checks does the normal read-write root start.
- [run-fusionvolatile.mount](run-fusionvolatile.mount) is a bounded tmpfs unit. Applications must choose this location for expendable files. Persistent state belongs elsewhere.
- [arm-bootloader.in](arm-bootloader.in) records a root-only, volatile request. [shutdown.in](shutdown.in) unmounts the old root and checks the marker and helper before consuming the request. [restart.c](restart.c) uses one fixed reboot target. [tx.c](tx.c) relays exit status. The RAM Diagnostics host reader does not implement the server status protocol.

The template markers `@VERSION@`, `@IDENTITY@` and `@UUID@` must stay unresolved in this repository. No private substitution files, packaged checking tools, Debian image or physical partition writer are included. See [Fusion3s](../../docs/fusion3s.md).

**仅供源码审阅。** 这些模板用于可写的原生根系统，不能直接运行。设备身份核验、分区保护与文件系统标识由本机独立提供。日志回放阶段可能写盘，不能当作只读救援。一次性返回维护入口依赖正常关机和引导器支持。启动失败时没有自动切换系统的保证。
