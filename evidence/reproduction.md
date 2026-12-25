# Rebuild comparison · 独立复建核对

The source preview was tested with local copies of the three [pinned inputs](../kernel/inputs.sha256). An isolated ARM64 Linux guest ran the repository's build script under QEMU/HVF on Apple Silicon. The guest had no networking or USB passthrough. The Alpine toolchain was already available locally. A fresh download on an unrelated host remains untested.

| Comparison with the physical-test artifacts | Result |
|---|---|
| Reconstructed Wi-Fi source diff | SHA-256 matched the original merged patch |
| ARM64 Image, board.dtb, final .config, modules.order | Each byte-identical |
| Modules | Identical member list and all 262 module payloads byte-identical |
| modules.tar.gz | Different archive hashes. All 262 member modification times differed |
| RAM images repacked from the rebuilt kernel | Both byte-identical to the reference images |
| Guest tests using the same kernel bytes | 18/18 expected outcomes, including simulated USB host and failure cases |
| Local pseudo-terminal | 4/4 expected outcomes, including malformed and wrong-version reports |

The kernel's ARM64 image span was 16,646,144 bytes at offset zero. The remaining space before the tested loader's 30 MiB DTB location was 14,811,136 bytes. Compressed length alone cannot establish this. See [artifact fingerprints](build.json) and [guest cases](vm.tsv).

本轮仅使用已有公开输入的本地副本和隔离虚拟机，不接入实体设备。模块归档时间戳不同，逐个模块内容相同。设备实测结果来自此前的硬件记录。未在另一台全新电脑上验证从零下载及复建。
