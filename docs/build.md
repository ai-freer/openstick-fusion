# Rebuilding the experiment · 离线构建

Use a fresh disposable workspace. No command below writes a device. Run the kernel build on **native ARM64 Linux** or in an ARM64 Linux VM. The RAM packaging and test host used here was **Apple Silicon macOS**. Move only the build outputs between these environments. The procedure ends at offline verification.

## Select a profile · 选择版本

The examples in sections 1–3 below default to Fusion2. For the [Fusion3s profile](fusion3s.md), use the same pinned inputs and the following commands instead. Run the first line on ARM64 Linux and the remaining lines on the packaging host after transferring the matching artifacts. Use fresh output directories.

```sh
sh kernel/build.sh --fusion3s "$INPUTS" ../fusion3s-build
K=../fusion3s-build/artifacts
python3 -B ram/build.py --fusion3s "$K" ../fusion3s-ram
python3 -B ram/verify.py --fusion3s "$K" ../fusion3s-ram
python3 -B ram/vm.py --fusion3s ../fusion3s-ram --usb "$K"
```

Compare the [Fusion3s fingerprints](../evidence/fusion3s.json). The diagnostic reader also accepts `--fusion3s` to select the expected RAM report version. Never combine it with the VM's Helio control profile. The production server uses a separate status protocol.

默认仍为 Fusion2。上面的 Fusion3s 命令要全程使用同一版本的内核、模块与 RAM 工具。第一行沿用下文第 2 节的 INPUTS 路径。两版的 DTB 相同，模块不可混装。原生服务器启动镜像不在此流程中。

## 1. Collect the three public inputs

Download them separately into an empty directory outside the checkout. Use the exact names below. No automatic downloader, package installation or GitHub account is required.

| Local filename | Upstream |
|---|---|
| `linux-6.18.71.tar.xz` | [Linux stable archive](https://cdn.kernel.org/pub/linux/kernel/v6.x/linux-6.18.71.tar.xz) |
| `e878c428.patch` | [Helio RX patch](https://github.com/Helio7777/linux-ufi/commit/e878c428b1303170ff2d245896fa9656f869157f.patch) |
| `995-wcn36xx-sessionized-concurrency-basics.patch` | [ImmortalWrt community patch 995](https://raw.githubusercontent.com/lkiuyu/immortalwrt/05d3cf2aff0bfc8ec0abdaf057215fc8504b378c/target/linux/msm89xx/patches-6.18/995-wcn36xx-sessionized-concurrency-basics.patch) |

[Input hashes](../kernel/inputs.sha256) pin the bytes tested. The kernel archive was compared to the published digest. An independent OpenPGP verification is still outstanding. Verify provenance before use. A regenerated GitHub patch can change formatting. If a hash differs, stop and review.

## 2. Build the kernel

From the repository root set INPUTS to the directory above. Use Python 3.11+ with lzma, GNU tar, xz, a native GCC and binutils toolchain, make, Perl, bash, flex, bison, bc, pkg-config, standard Unix tools, plus development headers for libc, OpenSSL and ELF. The reference environment used GCC 14.2 and binutils 2.44. Allow several GiB of scratch space. Each destination must be new.

```sh
INPUTS="$HOME/fusion-inputs"
python3 -B kernel/prepare.py "$INPUTS" ../delta-check
JOBS=4 sh kernel/build.sh "$INPUTS" ../fusion-build
```

The optional first command verifies both patch contexts and the combined diff. The second repeats preparation, runs olddefconfig with the final tested configuration, checks critical flags, builds Image, DTB and modules, and places results in `../fusion-build/artifacts`. A module tree must match its kernel. Do not install it into a different system. The three standalone modules are for TUN and virtual USB tests. Only tun.ko enters Diagnostics.

## 3. Package and verify RAM images

On the Mac, point K to an artifact directory containing Image, board.dtb, tun.ko, dummy_hcd.ko and cdc-acm.ko. Install clang and an ELF-capable linker. Set LLD to ld.lld or use rust-lld from the Apple Silicon Rust toolchain. The packaging scripts use Python's standard library. No signing key or device is needed.

```sh
K=../fusion-build/artifacts
python3 -B ram/build.py "$K" ../fusion-ram
python3 -B ram/verify.py "$K" ../fusion-ram
python3 -B ram/test_reader.py
python3 -B ram/vm.py ../fusion-ram --usb "$K"
```

Set QEMU to an ARM64 QEMU executable with HVF if it is outside the default Docker Desktop location. Tests use a virtual machine with no host network, disks or USB passthrough. The 2G case allocates 2 GiB. The Android v0 images retain a single DTB after the gzip stream. The header ID is the legacy Android format field. Use SHA-256 for file comparisons. The reader keeps the historical HELIO delimiters for serial compatibility.

Compare [recorded file hashes](../evidence/build.json). Changes to toolchains or compression libraries can change the bytes. Do not interpret a valid header or guest boot as clearance for physical media.

## 中文速查

先把表中三份公开文件按指定文件名放到仓库外，准备步骤会核验输入和生成补丁的散列。设备树、最终配置随仓库提供。内核编译在原生 ARM64 Linux 或对应虚拟机内执行。将 artifacts 目录复制到 Mac 后再封装与验证。测试模块用于虚拟主机，正式救援镜像不带它们。

所有输出使用新目录。遇到校验差异先调查，不要改散列来跳过检查。本仓库不含 Debian 安装器，也不会自动探测、挂载或刷写真实设备。上机前请阅读[恢复边界](recovery.md)。

## Offline checks and result interpretation · 离线检查与结果判读

Run from the repository root with Python 3.11+ and assertions enabled. These five commands require no board, images or QEMU. The PTY test uses local pseudo-terminals.

```sh
python3 -B tests/check.py
python3 -B tests/test_audit.py
python3 -B ram/test_reader.py
python3 -B ram/test_vm.py
python3 -B tools/audit.py
```

The full VM command in section 3 must finish with `SUMMARY passed=18/18 rescue=8/8 diagnostics=10/10`. Omitting `--usb` selects 15 cases. Explicit USB cases require matching modules and cannot be combined with `--control`. Filters apply to both roles, so `--only DELIVERY` selects two tests. Empty selections, unsupported combinations and missing USB module files fail before boot. Each USB fixture checks module versions during preparation. DELIVERY exercises the real Rescue refusal on a foreign DT. Successful exports use synthetic fixtures. The virtual host verifies that read-write open is refused. It does not send writes to physical storage.

**Serial reader semantics.** The reader is separate from the offline suite. It requires an explicitly selected Mac ACM port. Keep its output private. The default mode returns the first compatible frame, even if it reports a storage failure. Use `--strict` when a caller needs the tested board profile. A valid WAIT_MMC frame can wait for a later report within 24 seconds. Checks include the release, DT, reported RAM, geometry, GPT, boot-area and user-area read-only state, TUN and USB status. Duplicate, missing and unexpected fields fail. A match cannot establish physical identity or restore safety.

| Exit | Meaning | 中文 |
|---|---|---|
| 0 | Frame received in default mode, profile matched in strict mode | 默认仅收到兼容报告，严格模式才代表字段通过 |
| 1 | Timeout, disconnect or I/O error | 超时、断开或读写错误 |
| 2 | Invalid arguments or device selection | 参数或端口选择不符 |
| 3 | Strict profile mismatch | 严格模式下诊断字段不符 |

完整虚拟机测试需核对 18 项及两组计数。未带 USB 参数时默认 15 项。空选、参数冲突和缺少 USB 模块文件会在启动前退出，模块版本在准备 USB 用例时检查。串口接收器不属于离线测试。默认输出可能包含存储故障。自动化判定应使用 `--strict`，等待存储就绪的总时限为 24 秒。即使字段通过，也不能据此确认实物身份、可刷写性或恢复能力。
