# Booting Debian 13 on a Snapdragon 410 Wi-Fi stick without a host computer

**A Linux 6.18 migration, offline diagnostics and read-only rescue on one upgraded UFI001C-compatible board**

[中文版](debian-13-migration.zh-CN.md) · OpenStick Fusion contributors · 2026-12-25 · [OpenStick community report #106](https://github.com/OpenStick/OpenStick/issues/106) · [Tested revision 5a9713f](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/README.md)

For the last boot, we unplugged the stick from the Mac and connected it to a USB wall adapter. Until then, if the boot partition was unusable but Fastboot was still accessible, the Mac could supply a temporary kernel. On wall power, the stick had to find its own root filesystem, join Wi-Fi and bring the services up.

At the first recorded sample, the system had been up for 712 seconds and associated with Wi-Fi for 703. All 17 monitored units were active. One other counter stood out. The video service had already timed out once. We kept that counter in the report.

This article follows the decisions that led to that cold boot. The one we would repeat first on another headless board is simple. **Before replacing the default kernel, give the device a way to tell you how far it got when Wi-Fi fails.**

> **Scope and safety** — This is a field report on one unit. Partition numbers, load addresses and storage geometry apply to that unit. We have never restored the backup to physical hardware. Stop at offline testing if you lack an independent recovery path. A read-only export still exposes all exported data to the host. Use a trusted host, disable automount and decline initialization or repair prompts. [Recovery limits](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/docs/recovery.md)

## 1. Identify the board before interpreting the numbers

| Item | Observation |
|---|---|
| SoC and loader | Qualcomm Snapdragon 410 (MSM8916), four Cortex-A53 cores, ARM64, LK1ST |
| Board | Device tree compatible string `thwc,ufi001c`, PCB revision unconfirmed, no SIM slot |
| RAM | Device tree reported 2,048 MiB. Diagnostics read 2,025,456 KiB from Linux MemTotal. |
| eMMC | 61,071,360 logical sectors of 512 bytes, or 31,268,536,320 bytes in the user area, plus two 4 MiB hardware boot areas |
| Before | Debian 11.2, Linux 5.15.0-handsomekernel+ |
| After | Debian 13.8 arm64, Linux 6.18.71-ufi-fusion2, wall power and Wi-Fi |

A “2+32” label gives you nominal capacities. The 2 GiB figure here comes from the memory described by the device tree. Linux reports a separate total for the memory it manages. Two nominally 32 GB sticks can expose different sector counts. Even the compatible string comes from the tree loaded for that boot. It cannot confirm PCB revision, button wiring or partition layout on its own. [Measurements](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/evidence/hardware.json) · [Board profile](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/ram/board.h)

That distinction matters when interpreting errors. For example, a different number of GPT entries can cause our single-board checker to report failure. Compare the disk geometry and the supported profile first. A FAIL result alone is insufficient grounds for repairing a partition table.

## 2. What does a readable backup prove?

With the old Debian installation still working, we rebooted into Fastboot through software, checked partition sizes and returned to the OS. Then we looked for a way back in if the OS could no longer boot.

| Test | Observation | Still unknown |
|---|---|---|
| Press reset just after applying power, twice | Debian booted both times | Whether a reliable physical Fastboot sequence exists |
| Hold reset before applying power | Qualcomm 9008 enumerated and a Sahara v2 chip information query succeeded | EDL storage access. We loaded no programmer. |
| Restore to ordinary files and a blank virtual disk | Hashes, GPTs, boot partition checks and read-only filesystem checks passed. Selected ARM64 programs ran. | Whether the physical board would boot after a write-back |

The **original 5.15 kernel** ran RAM Rescue for the full cold capture. We saved the eMMC user area, boot0 and boot1 separately. The latter two are independent hardware regions. Appending them to the user-area file would misrepresent the device. We did not capture RPMB.

Our second isolated VM failed to mount the restored ext4 filesystems on its first attempt. The helper kernel lacked the CRC32C module. Once we added it, both p14 and p15 mounted with `ro,noload`. That failure changed our troubleshooting order. Before attempting a repair, preserve the original, compare the copy's digest and check whether the verification kernel can handle the filesystem.

When we later tried Rescue with 6.18, we compared the front and rear GPT windows, p11, p12, boot0 and boot1 against the cold backup. All six matched. The four user-area windows totalled 68,191,744 bytes, about 0.218% of that area. The two hardware boot areas were counted separately. That is why we describe the later check as a **partial reread**. [Offsets and lengths](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/evidence/hardware.json)

## 3. How far did the kernel get without a network?

We built two small ARM64 programs, each running as PID 1 in its own RAM boot environment. Neither offers a login shell. The choice of environment determines what the USB host can see.

| Environment | What becomes available | Question it answers |
|---|---|---|
| [Diagnostics](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/ram/diagnostics.c) | A USB ACM serial report, no disk | Did userspace start? How far did the memory, TUN, eMMC and GPT checks get? |
| [Rescue](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/ram/rescue.c) | Read-only media and a status port if the guards pass | Can the host read the user area and hardware boot areas separately? |
| Daily server | A dedicated initramfs mounts the Debian root, then networking and services start | Can the board cold-boot without the computer? |

Diagnostics verifies both GPT checksums and checks that the tables agree. It then compares the expected ranges for p11, p12, p14 and p15. Rescue has a different job. A damaged GPT can be a reason to recover data, so export does not depend on a complete GPT. Rescue checks the medium type, capacity and sector size, sets runtime read-only protection on the user area and verifies the read-only state of each USB logical unit before binding the controller.

With both hardware boot areas present and read-only, the host can see three regions. With neither present, it gets the user area alone. With exactly one present, Rescue stops. If nothing enumerates on the host, a guard may have stopped startup before USB binding. Keep those checks in place while investigating.

### What to look for in a serial report

A `WAIT_MMC` frame is already a complete message, even though storage checks are still pending. In default mode the [host reader](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/ram/read_status.py) returns 0 when it receives a compatible frame. We added `--strict` for callers that need a verdict on the reported fields.

| Observation | Interpretation |
|---|---|
| `WAIT_MMC` | Strict mode waits for a later frame within a 24-second total window. Timeout returns 1. |
| `NO_MMC`, `RO_FAILED` or `SIZE_MISMATCH` | Strict mode returns 3. Keep the error information and check the medium and board profile. |
| `READ_ONLY` | GPT, layout, boot areas and the remaining required fields still have to match. Strict mode returns 0 only for a complete match. |

Even a strict match establishes only what was reported. It cannot authenticate the physical device or prove that a bare-metal restore will work.

## 4. Both kernels created a TUN device. Only one passed the routing test.

Before moving services over, we booted the same Debian 13.8 test root under two kernel builds in QEMU. Both brought up systemd and udev. Both created a TUN device. The difference appeared when we added rules for another routing table inside a separate network namespace.

| Debian VM check | 6.12.112-ufi-lab | 6.18.71-ufi-fusion2 |
|---|---:|---:|
| Matching modules | 256 | 262 |
| systemd, udev and TUN creation | Passed | Passed |
| IPv4 and IPv6 policy routing | Both failed | Both passed |
| Service cgroup `cpu.max` | Absent | Present |

Our first 6.18 build had the same routing problem. We enabled `CONFIG_IP_MULTIPLE_TABLES`, `CONFIG_IPV6_MULTIPLE_TABLES` and `CONFIG_FIB_RULES`, along with `CONFIG_CFS_BANDWIDTH` and the required legacy iptables modules. The revised build produced the results above. These observations apply to the tested configurations. [Kernel config](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/kernel/fusion.config) · [Comparison data](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/evidence/checks.json)

We now test networking at three levels. Diagnostics queries TUN features. The Debian VM actually creates and deletes a TUN device and tests policy rules. A separate RAM environment on the physical stick checks association, DHCP and reconnection. Each catches failures the previous test cannot see.

Two details help when comparing results. The Debian VM used a 115-package test root. The [194-package inventory](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/rootfs/packages.tsv) belongs to a later candidate system. A third kernel, `6.12.112-ufi-stable`, served as the original Helio control for the RAM tests. It is distinct from the `-ufi-lab` build in the table.

## 5. Put the new root in a file and test the way out

The original Debian root was on p14. We put a new ext4 filesystem in a 6 GiB sparse file on p15 and mounted it through a loop device. The trial left p14 unmounted. The diagram shows the arrangement **after the default boot change** on this particular unit.

```text
LK1ST
  └─ p12   Android boot image
       ├─ Linux Image + DTB
       └─ server initramfs
            └─ p15   ext4
                 └─ 6 GiB sparse file
                      └─ loop → ext4 → / → Debian 13.8 → systemd

p14   Debian 11.2   [unmounted]
```

The arrangement let us rehearse the exit. At the end of the trial, we unmounted the inner root, released the loop device and unmounted the outer p15 filesystem, in that order. We saw the physical device boot Debian 11 again. Only then did we back up and change p12 and read back the entire 64 MiB boot partition.

**Returning from a temporary boot and recovering from a failed default boot are separate tests.** The old root remains on p14, but it cannot start on its own if p12 breaks. The new server marked p1 through p14 read-only at partition level. The outer filesystem on p15 remains writable. Its free space must accommodate future growth of the sparse file. Adding the two free-space figures would double-count capacity.

The server initramfs depends on this unit's partition and filesystem identities. We omitted it from the repository. Neither RAM tool can replace it. Writing the inner ext4 file directly to p15 would destroy the intended layout. [Boot and storage design](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/rootfs/README.md)

## 6. Why did services fail after Wi-Fi came up?

We used Helio's Wi-Fi-only tree and WCN3620 receive checks, kept WCNSS enabled and disabled the unused cellular path. The GPIO assignments came from upstream. We also selected two multicast filter changes from lkiuyu's ImmortalWrt patch 995. We did no per-patch A/B testing, so we cannot attribute stability to a particular change. [Sources and credits](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/ACKNOWLEDGEMENTS.md)

Using the unit's own firmware and calibration, the separate radio test passed scanning, 2.4 GHz WPA2 association, DHCP, gateway access and deliberate disconnection and reconnection. Some services still failed intermittently in the full system. They tried to bind before their required addresses had been assigned. We added bounded waits for the specific addresses and checked whether the listeners came up.

These samples came from the same cold boot on wall power.

| Metric | 11 min 52 s after boot | 18 min 02 s after boot |
|---|---:|---:|
| Active units | 17/17 | 17/17 |
| Cumulative restarts across 16 reporting services | 0 | 0 |
| Wi-Fi association time | 703 seconds | 1,073 seconds |
| Signal | −51 dBm | −51 dBm |
| Highest sensor reading at sample time | 52 °C | 48 °C |
| Available memory | 1,736,700 KiB | 1,741,220 KiB |
| Cumulative video service timeouts | 1 | 1 |

The association counter advanced by 370 seconds over the 370-second interval. The timeout counter did not increase. The early read succeeded on retry. A separate later probe counted 189 and 218 valid fragments across two streams without saving any frames. Another peripheral returned HTTP 405. We recorded reachability alone for that check.

The owner reported **13 days** of stable daily use following the conversion. Two early samples cannot establish uninterrupted uptime or an availability percentage. [Wall-power samples](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/evidence/wall-samples.json) · [Separate probe summary](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/evidence/checks.json)

## 7. What can you verify without the board?

Start in a clean copy of the [published revision](https://github.com/ai-freer/openstick-fusion/tree/5a9713f58d2374f46717bfa6dd0e0b332fa5a426) with Python 3.11 or later. The serial regression suite requires a system with pseudo-terminals. Leave the stick disconnected.

```sh
python3 -B tests/check.py
python3 -B tests/test_audit.py
python3 -B ram/test_reader.py
python3 -B ram/test_vm.py
python3 -B tools/audit.py
```

These commands check the files, consistency of historical summaries, privacy rules, serial verdicts and VM test selection. **They do not boot the full 18-case suite.** Follow the [offline build guide](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/docs/build.md) for the kernel, DTB, matching modules and two RAM images. We built the kernel on ARM64 Linux and ran the full suite with QEMU/HVF on Apple Silicon macOS.

With virtual USB enabled, look for `SUMMARY passed=18/18 rescue=8/8 diagnostics=10/10`. Three cases exercise USB. The other 15 are the default set, already counted in the 18. The actual Rescue initramfs stops as expected on a foreign virtual board. Successful exports use synthetic media. The virtual host reads boundary markers and confirms that a read-write open is refused. The test sends no writes to physical media. [Case list](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/evidence/vm.tsv)

In our environment the rebuilt kernel, DTB, configuration, 262 individual modules and both RAM images matched the reference files byte for byte. Module timestamps differed in the archive, and the compressed archive had a different digest. [Rebuild comparison](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/evidence/reproduction.md) · [Artifact fingerprints](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/evidence/build.json)

This is a [lab kernel](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/SECURITY.md) with module signing and some hardening options disabled. Independent OpenPGP verification of the upstream kernel archive remains outstanding. The public project omits the server root filesystem, proprietary firmware and flashable images.

## 8. Three observations that would help from a second board

If you already have results from another upgraded MSM8916 stick, we would especially value these details.

1. **Memory.** Can you confirm the PCB marking? How much memory do the banks passed by the loader describe, and what does Linux report as MemTotal?
2. **Recovery.** Without relying on the running OS, how far have you actually got? Distinguish enumeration, queries, storage reads and demonstrated restoration.
3. **Wi-Fi.** With its own calibration data and wall power, can the unit associate, obtain an address and reconnect after disconnection?

Failures are useful too. Please do not flash a working device to answer these questions. The [report template](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/CONTRIBUTING.md) asks for redacted counts, board identification evidence, versions and the stage reached. Keep raw logs, disks, network identifiers, credentials and radio calibration private. Observations are welcome in the [community thread #106](https://github.com/OpenStick/OpenStick/issues/106).

Thanks to [OpenStick](https://github.com/OpenStick/OpenStick), [Helio7777/linux-ufi](https://github.com/Helio7777/linux-ufi), [lkiuyu/immortalwrt](https://github.com/lkiuyu/immortalwrt), the MSM8916 mainline community, Debian and postmarketOS. Article by OpenStick Fusion contributors under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit the authors, link to the source and indicate changes. Project tools use MITNC-1.0 and the board DTS uses GPL-2.0-only. See the [component licenses](https://github.com/ai-freer/openstick-fusion/blob/5a9713f58d2374f46717bfa6dd0e0b332fa5a426/LICENSE.md).
