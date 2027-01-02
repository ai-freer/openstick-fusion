# Source preview review · 公开前审计

**Local source review · Fusion2 and Fusion3s.** Scope covers the source candidate, measurements and documentation. This review does not authorize publication. The project has no release binaries.

## What crossed the boundary

| Input | Included | Excluded or pending |
|---|---|---|
| Original hardware checks | One geometry, six byte ranges, status fields and two aggregate samples | No raw logs, device IDs, network endpoints, hostnames, personal content, video, serials or partition identifiers |
| Debian candidate | 194 package names and versions, boot architecture | No private package source, live service files, SSH material, assembled server initramfs or root filesystem |
| Native root | Unpopulated BootOnce templates and synthetic storage counters | No identity block, filesystem identifier, site configuration, raw deployment log or migration package |
| Kernel | Two resolved configs, modified DTS, three input hashes and preparation code | No packaged patches, third-party source archives, compiled code, calibration or firmware |
| RAM tools | C, headers, Python, simulated media tests and fixed USB product labels | No disk images, cold backups, programmer or device writer |
| Build comparison | Fingerprints of reproducible lab outputs and test outcomes | No hashes of personal disk data, private evidence index or source history |

The reported geometry, specific software versions and uncommon board combination may still identify this experiment to someone who knows it. The USB serial strings in the two RAM tools and the native boot guard are fixed lab constants. The status reader operates on a user-selected character device. Keep its output private. The offline checks below require no device.

## How to repeat the review

1. Inspect the changes and retained notices against [provenance](../ACKNOWLEDGEMENTS.md) and the [license matrix](../LICENSE.md). Check public links and inspect raw strings, test fixtures, USB labels and comments. Never import a private repository's history.
2. Run all seven checks in the [README](../README.md). The audit uses an explicit file list, rejects unknown entries including ignored files, checks file types, and matches the [snapshot digests](../MANIFEST.sha256). Keep build outputs outside the checkout. A failed check prints locations for known files and withholds matched values.
3. Review both staged content and every reachable commit, author and committer metadata, tags and remotes separately. Inspect an exported tree and repeat all checks there. The scanner skips the root Git directory. A digest list can detect drift against the reviewed snapshot. A person able to edit it can also change the files.
4. Before updating the manifest review each changed file, confirm provenance and document any new paths. Recalculate SHA-256 over the reviewed files in sorted path order, excluding the manifest itself. Recheck the exported tree.

The scanner uses patterns for contact data, addresses, credentials, identifiers, control characters and some high-entropy strings. It can miss personal names, unrecognized secrets and unusual encodings. Its result is one input to manual review. It performs no upstream downloads, vulnerability assessment, signature verification or license adjudication.

## Candidate review · 2026-12-25

- The [component licenses](../LICENSE.md) cover this source preview. Compare the DTS modification notice with the credited upstream file. Check new contributions and third-party terms for every release.
- The scanner tests compressed IPv6, Wi-Fi configuration QR text, quoted network names, age identities and opaque strings. Pattern and entropy checks can miss real credentials and flag benign input. Review strings resembling hashes separately, especially 40- and 64-digit hexadecimal values.
- Verify each published ref and its authors, committers, messages, tags and signatures separately from the file scanner. A clean candidate directory cannot certify a later commit or a hosting account. Export only the reviewed candidate for the first public snapshot. Keep local draft history with its earlier licensing information private.
- The input hashes pin the bytes tested. Verify the upstream archive signature independently. Review both external patches before shipping modified third-party source or binaries. Kernel, RAM or Debian images require separate reviews.
- Preserve the [historical measurements](../evidence/README.md) when testing a revision. Record fresh results separately. Do not transfer earlier hardware claims to different binaries.

## 中文摘要

本版采用[分组件许可](../LICENSE.md)。只收录白名单内的源码、说明、公开构建材料指纹和脱敏指标。历史实测与当前离线回归分开记录。原始日志、磁盘、服务配置、主机与网络身份保留在仓库外。稀有硬件组合仍有间接识别风险。

清单只能确认文件内容，无法替代 Git 全历史、署名、标签和附件审查。人工复核疑似散列、未标记的凭据和其他编码。公开候选变更后须重新导出并运行检查。仍需独立核验上游源码签名。补丁、固件和镜像分发须另审。
