# SPDX-License-Identifier: LicenseRef-MITNC-1.0
# Copyright (c) 2026 OpenStick Fusion contributors
"""Fast offline checks. Run with Python 3.11+ and assertions enabled."""
import ast
import hashlib
import json
import re
import sys
from pathlib import Path

if not __debug__:
    raise SystemExit("Assertions must be enabled")
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from tools.audit import FILES, flags


def read(name):
    return (root / name).read_text(encoding="utf-8")


def data(name):
    return json.loads(read("evidence/" + name + ".json"))


for name in FILES:
    assert (root / name).is_file(), name
    if name.endswith((".c", ".h", ".py", ".sh")):
        lines = read(name).splitlines()
        offset = int(lines[0].startswith("#!"))
        prefix = "//" if name.endswith((".c", ".h")) else "#"
        assert lines[offset] == f"{prefix} SPDX-License-Identifier: LicenseRef-MITNC-1.0", name
        assert lines[offset+1] == f"{prefix} Copyright (c) 2026 OpenStick Fusion contributors", name
    if name.endswith(".py"):
        ast.parse(read(name))
    if name.endswith(".md"):
        for link in re.findall(r"\]\(([^)]+)\)", read(name)):
            if link.startswith("https://"):
                continue
            path = link.split("#")[0]
            target = ((root / name).parent / path).resolve() if path else root / name
            assert target.is_relative_to(root) and target.is_file(), name

for license_name in ["MITNC-1.0", "CC-BY-4.0", "GPL-2.0-only"]:
    assert f"LICENSES/{license_name}.txt" in read("LICENSE.md")
terms = read("LICENSES/MITNC-1.0.txt")
assert hashlib.sha256(terms.encode()).hexdigest() == (
    "02dd6c56de6790c2e536ca295e019fb9a2e9e338157aa32b573892a74ab60465"
)

hw = data("hardware")
d = hw["diagnostics"]
assert hw["units"] == 1 and hw["operator_observation_days"] == 13
assert hw["continuous_monitoring"] is False
assert d["storage"] == "READ_ONLY" and d["boot0_ro"] == d["boot1_ro"] == "YES"
assert d["MPSS"] == "DISABLED" and d["WiFi"] == "NOT_STARTED"
assert d["DT_memory_MiB"] == "2048" and d["MemTotal_KiB"] == "2025456"
assert all(d[k] == "OK" for k in ["GPT_primary", "GPT_backup", "GPT_pair", "layout_p11_p12_p14_p15"])
header = read("ram/board.h")
assert "USER_SECTORS 61071360UL" in header
size = int(d["bytes"])
assert size == 61071360 * int(d["sector"]) == 31268536320
assert f'USER_BYTES_TEXT "{size}"' in header
parts = [tuple(map(int, line.split(","))) for line in re.findall(r"_RANGE ([0-9,]+)", header)]
assert parts == [(11,524288,526335), (12,526336,657407), (14,659456,7405534), (15,7405568,61069311)]
ranges = [("USER", 0, 34*512), ("USER", size-33*512, 33*512)]
ranges += [("USER", a*512, (b+1-a)*512) for _, a, b in parts[:2]]
ranges += [(name, 0, 4*1024**2) for name in ("BOOT0", "BOOT1")]
assert ranges == [(r["region"], r["offset"], r["bytes"]) for r in hw["rescue_matching_ranges"]]
samples = data("wall-samples")
assert [r["uptime"] for r in samples] == [712,1082]
assert [r["wifi_station_s"] for r in samples] == [703,1073]
assert [r["temp_max_mc"] for r in samples] == [52000,48000]
for r in samples:
    assert r["units_active"] == 17 and r["restart_counters"] == 16
    assert r["cam_timeout_events"] == 1 and r["protected"] == 14
    for k in "k_storage k_fault k_wifi k_oom failed wifi_disconnects service_restarts p14mnt".split():
        assert r[k] == 0

summary = data("checks")
assert summary["scope"] == "historical_summary"
vm = summary["debian_vm"]
assert vm["debian"] == "13.8" and vm["test_root_packages"] == 115
lab, fusion = vm["kernels"]
assert lab["release"] == "6.12.112-ufi-lab" and fusion["release"] == d["kernel"]
assert [lab["modules"], fusion["modules"]] == [256, 262]
for case, supported in [(lab, False), (fusion, True)]:
    assert case["systemd_udev"] is True and case["tun_created"] is True
    assert all(case[key] is supported for key in ("rule4", "rule6", "cpu_max_visible"))
assert f"CONTROL = '{summary['ram_control']['release']}'" in read("ram/build.py")
physical = summary["physical"]
assert physical["units"] == hw["units"] and physical["physical_restore_tested"] is False
assert physical["full_cold_capture_kernel"] == "5.15"
assert physical["fusion2_readback_ranges"] == len(ranges)
assert physical["trial_returned_to_old_os_before_default_change"] is True
radio = physical["radio_in_separate_ram_environment"]
assert all(radio[k] is True for k in ("association", "dhcp", "gateway", "reconnect"))
wall = physical["wall_boot"]
assert wall["cold_start"] is True and wall["host_attached"] is False
for r in samples:
    assert wall["active_units"] == r["units_active"]
    assert wall["restart_counters"] == r["restart_counters"]
    assert wall["observed_restarts"] == r["service_restarts"]
probe = physical["later_probe"]
assert probe == {"valid_fragments": [189, 218], "http_status": 405, "reachability_only": True}
for suffix, days in [("", "13 days"), (".zh-CN", "13 天")]:
    report = read(f"reports/field-report{suffix}.md")
    for text in [days, fusion["release"], vm["debian"], lab["release"], "61,071,360", "2,025,456", "312.33",
                 "17/17", "9008", "−51", "p12", "p14", "p15", f"HTTP {probe['http_status']}"]:
        assert text in report, text
    assert f"| {lab['modules']} | {fusion['modules']} |" in report
    a, b = probe["valid_fragments"]
    fragments = f"{a} 和 {b} 个有效分片" if suffix else f"{a} and {b} valid fragments"
    assert fragments in report
    comparison = ([("两项均失败", "两项均通过"), ("未暴露", "可见")] if suffix else
                  [("Both failed", "Both passed"), ("Absent", "Present")])
    for row in comparison:
        assert f"| {row[0]} | {row[1]} |" in report
    for r in samples:
        for text in [f'{r["temp_max_mc"]//1000} °C', f'{r["wifi_station_s"]:,}', f'{r["mem_avail_kib"]:,} KiB']:
            assert text in report, text

expected = {"rescue": "DELIVERY WRONG WRITABLE BADBOOT ONE THREE USB_ONE USB_THREE",
            "diagnostics": "DELIVERY 2G GOOD PRIMARY SECONDARY MIXED LAYOUT BOUNDS SMALL USB_DIAG"}
rows = read("evidence/vm.tsv").splitlines()[1:]
assert len(rows) == 18
assert set(rows) == {f"{p}\t{c}\t{2048 if c=='2G' else 256}\tpass"
                     for p, cases in expected.items() for c in cases.split()}
packages = read("rootfs/packages.tsv").splitlines()
assert len(packages) == len({p.split()[0] for p in packages}) == 194
assert all(re.fullmatch(r"[a-z0-9][a-z0-9.+-]*(?::arm64)?\t[0-9a-zA-Z.+:~_-]+", p) for p in packages)
config = read("kernel/fusion.config")
records = data("build")
assert len(records) == 8 and all(re.fullmatch("[a-f0-9]{64}", v["sha256"]) and v["bytes"] > 0
                                 for v in records.values())
assert hashlib.sha256(config.encode()).hexdigest() == records["config"]["sha256"]
for opt in "IP_MULTIPLE_TABLES IPV6_MULTIPLE_TABLES FIB_RULES CFS_BANDWIDTH USB_CONFIGFS_MASS_STORAGE USB_CONFIGFS_ACM BLK_DEV_LOOP EXT4_FS".split():
    assert f"CONFIG_{opt}=y" in config.splitlines()
for opt in ("WCN36XX", "TUN"):
    assert f"CONFIG_{opt}=m" in config.splitlines()
dts = read("kernel/fusion.dts")
assert "SPDX-License-Identifier: GPL-2.0-only" in dts
assert re.search(r'&mpss\s*{\s*status = "disabled"', dts)
assert re.search(r'&wcnss\s*{\s*status = "okay"', dts)
assert "Modified by OpenStick Fusion contributors on 2026-12-25" in dts
assert "f05c5d8d" in dts and "no continuous pstore console" in dts
assert "# CONFIG_PSTORE_CONSOLE is not set" in config.splitlines()
inputs = read("kernel/inputs.sha256").splitlines()
assert len(inputs) == 3 and all(re.fullmatch(r"[0-9a-f]{64}  [\w.-]+", row) for row in inputs)
for fake in [".".join(["192","0","2","1"]), ":".join(["2001","db8","","2"]),
             ":".join(["aa"]*6), "name"+"@"+"example.invalid", "ss"+"id=sample",
             "-----BEGIN "+"PRIVATE KEY-----", "ghp"+"_"+"a"*30,
             "https"+"://example.invalid/?key=test", "/"+"Users"+"/example",
             "-".join("a"*n for n in [8,4,4,4,12]), "a"+chr(0)+"b"]:
    assert list(flags(fake)), "missed synthetic privacy marker"
print("PASS component licenses, links, bilingual summaries, hardware, samples, 18 VM records, 194 packages, build metadata and privacy probes")
