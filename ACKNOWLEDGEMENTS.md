# Upstream credits · 上游贡献

We learned from the boards, patches and failure reports shared by the following communities. The adaptation and testing here are independent. Please credit the original authors when reusing their work.

| Project | What we used |
|---|---|
| [Linux stable](https://cdn.kernel.org/pub/linux/kernel/v6.x/) | 6.18.71 sources and MSM8916 common device tree |
| [OpenStick](https://github.com/OpenStick/OpenStick) and [LK1ST fork](https://github.com/OpenStick/lk2nd/tree/c4075ddfcb576bf137227889fe606b324f611944) | Prior platform, boot process and [forced load addresses](https://github.com/OpenStick/lk2nd/blob/c4075ddfcb576bf137227889fe606b324f611944/app/aboot/aboot.c#L277-L304) |
| [Helio7777/linux-ufi](https://github.com/Helio7777/linux-ufi/tree/ufi-v6.12.112) | Starting configuration lineage, [Wi-Fi-only device tree](https://github.com/Helio7777/linux-ufi/commit/f05c5d8d043532f98a150aa6f977ef502fb372f5), [WCN3620 RX guards](https://github.com/Helio7777/linux-ufi/commit/e878c428b1303170ff2d245896fa9656f869157f) |
| [lkiuyu/immortalwrt](https://github.com/lkiuyu/immortalwrt/tree/05d3cf2aff0bfc8ec0abdaf057215fc8504b378c/target/linux/msm89xx) | Compared GPIO37 and LED GPIO20–22, referenced WCNSS, eMMC and USB choices. Only the first two multicast hunks of [patch 995](https://github.com/lkiuyu/immortalwrt/blob/05d3cf2aff0bfc8ec0abdaf057215fc8504b378c/target/linux/msm89xx/patches-6.18/995-wcn36xx-sessionized-concurrency-basics.patch) were used |
| [postmarketOS](https://postmarketos.org/) and [UFI001C port](https://github.com/roccoren/ufi001c-postmarketos/releases) | Earlier reference kernel and packaging research |
| [Debian](https://www.debian.org/releases/trixie/) and [systemd](https://github.com/systemd/systemd/tree/v257) | arm64 userspace and service requirements |
| [Alpine Linux](https://alpinelinux.org/), [QEMU](https://www.qemu.org/), [LLVM](https://llvm.org/), [GCC](https://gcc.gnu.org/) | Build and isolated test environments |
| [Qualcomm QDL](https://github.com/qualcomm/qdl/tree/v2.9.1) | Read-only chip information check, no storage access |

The Fusion DTS changes the board model and memory notes. Button and LED GPIO numbers match the Helio input. The [Helio headless router changes](https://github.com/Helio7777/linux-ufi/commit/a1e5519294f968b63d86b5c0ef38f14be40ed844) informed the [Fusion3s](docs/fusion3s.md) profile. It retains the Fusion2 Linux version, DTB and Wi-Fi delta.

Fusion2 keeps the upstream 6.18 common include, disables the cellular and video paths, and keeps USB peripheral mode. We did not adopt the AP concurrency, suspend or blanket power-saving changes from other patches. The driver sources carry Eugene Krasnikov's ISC notice, which must stay with those sources. The source preparation step modifies the original files in a fresh build directory and retains their notices.

特别感谢这些项目作者公开板级资料、代码和失败记录。我们贡献的是这台扩容样机的组合验证、配置选择、诊断与救援工具，以及一份可复核的故障记录。
