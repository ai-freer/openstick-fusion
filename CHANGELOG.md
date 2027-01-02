# Changes · 变更

## 2027-01-03 · Fusion3s shutdown and diagnostics / 关机与诊断

- Added an explicit close path for [native USB reports](rootfs/native/README.md) and a separate FD 3 helper. The PM8916 reboot watchdog accepted 120 seconds on the test unit. Runtime watchdog and panic reboot stayed off.
- Added an [optional console build](docs/build.md) without changing the baseline configurations. The kernel passed a virtual-machine control. One physical board failed the [retention checks](reports/field-report.md#update-log).
- 原生 USB 报告增加显式关闭路径，并提供独立的 FD 3 关闭助手。样机的 PM8916 重启看门狗接受 120 秒参数，运行期看门狗与 panic 自动重启保持关闭。
- 提供可选的 Console 构建，基线配置不变。同一内核在虚拟机中能留存测试标记，[实机留存检查](reports/field-report.zh-CN.md#更新记录)未通过。

## 2026-12-27 · Native boot guard / 原生启动保护

- Fusion3s and native Fusion2 now [retry initial missing eMMC read-only attributes](rootfs/native/README.md) and report both states before a protected stop. The kernel, DTB, modules and RAM tools are unchanged.
- 两版原生启动程序均为启动区只读属性迟到增加有限重试，并记录停止原因。无需更换内核和根文件系统。[实测范围](reports/field-report.zh-CN.md)

## Unreleased · Fusion3s

- Added a selectable 6.18.71-ufi-fusion3s kernel, version-pinned RAM builds, VM tests and Diagnostics reader support. Fusion2 remains the CLI default.
- Recorded the [native p15 transition](docs/fusion3s.md), BootOnce source templates, build fingerprints and synthetic storage comparison. Private deployment inputs remain separate.

Fusion3s 已用于日常运行。保留 Fusion2 的实测记录和回退配置，旧版 loop 根布局与新原生根不可混用。

## 0.1.0-preview · Source review

- Adopted MITNC-1.0 for project tools and CC BY 4.0 for original documentation and recorded GPL-2.0-only DTS provenance and modification date.
- Added explicit VM selection checks and counts, strict serial validation and privacy regression tests.
- Added a historical comparison summary and clarified risks, hardware limits and evidence scope in both languages.

历史采样、内核配置、构建指纹和原始 VM 用例表保持不变。新增验证只针对本地候选版本。

## 0.1.0-preview · Local review

- Bilingual field report for one Wi-Fi-only MSM8916 device with upgraded RAM and storage.
- Fusion2 kernel configuration, device tree and pinned input processing.
- RAM Diagnostics and Rescue code, serial receiver, synthetic negative cases and USB loopback.
- Boot samples, physical readback ranges, Debian candidate inventory and reproducibility data.

首版为本地审阅稿。没有刷机包、真实设备日志、专属身份或系统镜像。下一步优先寻找第二块板的可重复验证，补足物理恢复和长期采样证据。
