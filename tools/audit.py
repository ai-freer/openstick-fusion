# SPDX-License-Identifier: LicenseRef-MITNC-1.0
# Copyright (c) 2026 OpenStick Fusion contributors
"""Check the reviewed source snapshot. Never echo suspect content or unknown paths."""
import hashlib
import ipaddress
import math
import re
import stat
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = "MANIFEST.sha256"
FILES = set("""
.gitignore ACKNOWLEDGEMENTS.md CHANGELOG.md CONTRIBUTING.md LICENSE.md
LICENSES/GPL-2.0-only.txt LICENSES/MITNC-1.0.txt LICENSES/CC-BY-4.0.txt README.md README_CN.md SECURITY.md
docs/build.md docs/recovery.md docs/audit.md docs/debian-13-migration.md docs/debian-13-migration.zh-CN.md
docs/fusion3s.md evidence/fusion3s.json evidence/native-io.tsv evidence/boot-guard.tsv kernel/fusion3s.config
tests/test_boot_guard.py tests/test_native.py
evidence/README.md evidence/build.json evidence/checks.json evidence/hardware.json evidence/reproduction.md
evidence/vm.tsv evidence/wall-samples.json
kernel/build.sh kernel/fusion.config kernel/fusion.dts kernel/inputs.sha256 kernel/prepare.py
ram/board.h ram/build.py ram/diagnostics.c ram/diagnostics_fixture.h ram/diagnostics_usb.h
ram/read_status.py ram/rescue.c ram/rescue_fixture.h ram/test_reader.py ram/test_vm.py ram/usbhost.h
ram/verify.py ram/vm.py reports/field-report.md reports/field-report.zh-CN.md
rootfs/README.md rootfs/packages.tsv tests/check.py tests/test_audit.py tools/audit.py
rootfs/native/README.md rootfs/native/init.in rootfs/native/shutdown.in rootfs/native/arm-bootloader.in
rootfs/native/guard.c rootfs/native/tx.c rootfs/native/restart.c rootfs/native/run-fusionvolatile.mount
""".split())
DIRS = {str(Path(f).parent) for f in FILES} - {"."}
PATTERNS = {
    "user path": r"(?i)/(?:users|home|volumes|private/var/folders)/[^/\s]+|[a-z]:\\users\\",
    "mailbox": r"(?i)[\w.+-]+@[\w.-]+\.[a-z]{2,}",
    "network name": r"(?i)\.(?:home\.arpa|ts\.net|local)\b",
    "hardware address": r"(?i)\b(?:[a-f0-9]{2}[:-]){5}[a-f0-9]{2}\b",
    "identifier": r"(?i)\b[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}\b",
    "private material": r"-----BEGIN [\w ]*PRIVATE KEY|(?:ssh-rsa|ssh-ed25519)\s+AAAA",
    "credential": r"(?:gh[pousr]_|github_pat_|sk-|tskey-|AKIA|xox[baprs]-)[A-Za-z0-9_-]{14,}",
    "assignment": r"""(?i)\b(?:ssid|bssid|psk|imei|imsi|passwd|password|secret|token|api[_-]?key|authkey|serialno|partuuid|machine_id)["']?\s*[=:]\s*\S""",
    "wireless": r"(?i)\bWIFI:(?:T|S|P|H|E|A|I|PH2):|\bSSID\s+\S",
    "age identity": r"(?i)\bAGE-SECRET-KEY-1[A-Z0-9]{16,}",
    "url credentials": r"(?i)https?://[^\s/]+@|https?://\S+\?[^\s)]*=",
    "hidden character": r"[\x00-\x08\x0b-\x1f\x7f\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff]",
}


def flags(line):
    for kind, pattern in PATTERNS.items():
        if re.search(pattern, line):
            yield kind
    # Let ipaddress validate compressed groups and the unspecified address.
    addresses = (r"(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?![\w.])"
                 r"|(?<![\w:])[0-9a-fA-F]{0,4}:[0-9a-fA-F:]+(?![\w:])")
    for word in re.findall(addresses, line):
        try:
            ipaddress.ip_address(word)
        except ValueError:
            continue
        yield "IP"
    # Only exempt hexadecimal strings in recognizable digest contexts.
    # Undescribed hex data mixed into prose still needs review.
    for match in re.finditer(r"\b(?:[0-9a-f]{40}|[0-9a-f]{64})\b", line):
        before = line[:match.start()]
        if re.search(r'https://(?:raw\.)?github(?:usercontent)?\.com/[^\s)]+/$', before):
            continue
        if re.fullmatch(r'''\s*(?:(?:"sha256":|DELTA =)\s*)?["']?''', before):
            continue
        yield "unlabelled hex"
    # Slashes separate URL components but are valid inside standard Base64.
    cleaned = re.sub(r"https?://[^\s)]+", lambda m: m[0].replace("/", " "), line)
    for word in re.findall(r"[A-Za-z0-9_+/-]{32,}", cleaned):
        if re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", word):
            continue
        entropy = sum(n * math.log2(len(word)/n) for n in Counter(word).values()) / len(word)
        if (entropy > 4.5 and re.search(r"[A-Z]", word) and re.search(r"[a-z]", word)
                or entropy > 3.5 and re.fullmatch(r"[a-z0-9]+", word)):
            yield "opaque string"


def digest_list(contents):
    return "".join(f"{hashlib.sha256(contents[f]).hexdigest()}  {f}\n" for f in sorted(FILES))


def audit(root):
    errors, contents = [], {}

    def walk(folder):
        for path in folder.iterdir():
            key = path.relative_to(root).as_posix()
            info = path.lstat()
            if key == ".git" and stat.S_ISDIR(info.st_mode):
                continue
            if key in DIRS and stat.S_ISDIR(info.st_mode):
                walk(path)
                continue
            if key not in FILES and key != MANIFEST:
                errors.append("unreviewed entry (name withheld)")
                continue
            if not stat.S_ISREG(info.st_mode) or info.st_size > 256 * 1024 or info.st_nlink != 1:
                errors.append(key + " unsafe file type, link or size")
                continue
            raw = path.read_bytes()
            try:
                text = raw.decode("utf-8")
            except UnicodeError:
                errors.append(key + " invalid text")
                continue
            contents[key] = raw
            if key == "LICENSES/GPL-2.0-only.txt" and hashlib.sha256(raw).hexdigest() == (
                "77dc7854b1bdc02d96ab5e531e1023482c94dc4a24d28637e2d3d26554b33346"
            ):
                text = text.replace("\f", "")  # original license page breaks
            for i, line in enumerate(text.split("\n"), 1):
                for kind in set(flags(line)):
                    errors.append(f"{key}:{i} {kind}")
    walk(root)
    if set(contents) != FILES | {MANIFEST}:
        errors.append("incomplete snapshot")
    elif contents[MANIFEST] != digest_list(contents).encode():
        errors.append("snapshot changed since review")
    return errors


if __name__ == "__main__":
    findings = audit(ROOT)
    for finding in findings:
        print("REVIEW", finding)
    if findings:
        raise SystemExit(1)
    print(f"PASS {len(FILES)} source files + manifest, exact paths, sizes, UTF-8 and privacy patterns")
