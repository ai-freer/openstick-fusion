# Component licenses · 分组件许可

Copyright (c) 2026 OpenStick Fusion contributors

The following grants apply to the project-authored material in this tree. Keep the applicable notices with each component. Third-party rights remain with their holders.

| Material | Terms |
|---|---|
| [Board DTS](kernel/fusion.dts) | [GPL-2.0-only](LICENSES/GPL-2.0-only.txt). Adapted on 2026-12-25 from the [Helio Wi-Fi-only DTS](https://github.com/Helio7777/linux-ufi/blob/f05c5d8d043532f98a150aa6f977ef502fb372f5/arch/arm64/boot/dts/qcom/msm8916-thwc-ufi001c-nomodem-6.12.dts). The model and RAM comments changed. GPIO assignments match that source. |
| [Fusion2](kernel/fusion.config) and [Fusion3s](kernel/fusion3s.config) kernel configurations | Generated Kconfig data with Linux and Helio lineage. Project contributions to this configuration are distributed under GPL-2.0-only. Preserve the [upstream notices](ACKNOWLEDGEMENTS.md). |
| All C, header and Python files under `ram/`, project code and unit templates under `rootfs/native/`, scripts under `tools/` and `tests/`, `kernel/build.sh`, `kernel/prepare.py`, `.gitignore` | [MITNC-1.0](LICENSES/MITNC-1.0.txt) (MIT + NO CLAUDE). Keep the full license, identifier and required notices, including downstream restrictions. |
| Original Markdown prose throughout the tree, including the reports and guides | [CC BY 4.0](LICENSES/CC-BY-4.0.txt). Credit OpenStick Fusion contributors, link to the source and [license](https://creativecommons.org/licenses/by/4.0/) and indicate changes. Code examples authored for the project use MITNC-1.0. |
| `evidence/*.json`, `evidence/*.tsv`, `rootfs/packages.tsv`, `kernel/inputs.sha256`, `MANIFEST.sha256` | CC BY 4.0 covers original selection, arrangement and annotations to the extent those rights exist. We claim no exclusive rights over individual facts, names, versions or digests. Package listings grant no rights to the packages. |
| `LICENSES/`, quoted material and third-party references | Their respective notices and terms apply. |

## Source availability

The project code uses [MITNC-1.0](https://github.com/the-shop/mitnc/blob/v1.0/LICENSE), identified by `LicenseRef-MITNC-1.0`. This is a source-available license outside the OSI open source definition. Section 2 excludes Anthropic, PBC and the related parties and systems it defines. Independent users should read section 2(c) on their own use of tools and services. Commercial use is possible subject to the license. The restrictions apply only to the components listed under MITNC-1.0. They impose no extra conditions on the GPL or CC BY materials. Earlier grants, if any, remain in effect for the copies they cover.

## Distribution boundaries

This tree includes no kernel archive, external patch files, firmware, NV calibration, bootloader, system image or compiled binary. The build scripts consume [separate inputs](docs/build.md). Preserve WCN36xx notices including ISC. Check the rights for both upstream patches before redistributing patches or modified sources. Mark modifications and dates in affected files.

Before distributing any kernel binary, resolve rights for the build scripts required as corresponding source. Obtain a separate GPL-compatible grant if needed. For kernel, module or RAM boot image distribution, review the actual contents and provide complete corresponding source and build scripts as required by [GPLv2 section 3](LICENSES/GPL-2.0-only.txt). Check [Linux licensing rules](https://docs.kernel.org/process/license-rules.html) and review packages, source availability and firmware separately before distributing a [Debian filesystem](https://www.debian.org/CD/vendors/legal).

The [OpenStick notice](https://github.com/OpenStick/OpenStick#readme) describes commercial restrictions and separate Qualcomm firmware terms for upstream materials. We reference that platform for context. No endorsement, trademark rights, permission to reuse upstream images or license to proprietary firmware is implied.

## 中文说明

本项目按组件授权。设备树和内核配置中的项目贡献采用 GPL-2.0-only。自研 RAM 程序、头文件、原生启动程序与模板、构建与测试脚本、工具及代码示例采用 MITNC-1.0（NO CLAUDE），属于源码可见许可，第 2 条明确排除 Anthropic, PBC 及条款界定的关联方和系统。独立用户自行选用工具的条件见第 2(c) 条。再分发时保留许可与排除条款。原创文档及依法享有权利的数据编排、注释采用 CC BY 4.0。署名请使用 OpenStick Fusion contributors，附原始出处和许可链接，并说明修改。单个事实、版本、包名和散列不主张独占权利。

MITNC-1.0 的限制不适用于 GPL 或 CC BY 组件，也不追溯改变已授予的许可。分发内核二进制前，须核清对应源码所需构建脚本的授权，必要时另获 GPL 兼容许可。第三方材料保留各自条款。上游补丁、固件、校准数据、引导器和镜像均不随库分发。发布修改过的内核源码、二进制、RAM 镜像或 Debian 系统前，须分别核对许可、声明及对应源码提供方式。
