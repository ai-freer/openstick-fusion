# SPDX-License-Identifier: LicenseRef-MITNC-1.0
# Copyright (c) 2026 OpenStick Fusion contributors
"""Compile the production read-only check with synthetic syscalls on the host."""
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]

# One character per observation, repeating the final character indefinitely.
# An absent node fails open with ENOENT. All other faults are terminal.
STUBS = r"""
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef unsigned long u64;
#define SYS "synthetic"
static const char *stream[2];
static unsigned step, opens[2];
static char sample_at(int i) {
    size_t n = strlen(stream[i]);
    return stream[i][step < n ? step : n - 1];
}
static long OPEN(const char *name, int mode) {
    int i = !strcmp(name, SYS "boot1/ro");
    if (mode || (!i && strcmp(name, SYS "boot0/ro")) || opens[i]++ != step) abort();
    switch (sample_at(i)) {
        case '-': return -2;
        case 'o': return -40;
        default: return i;
    }
}
static long READ(int i, char *buf, size_t n) {
    if (n < 3) abort();
    switch (sample_at(i)) {
        case 'e': return 0;
        case 'r': return -2;
        case 's': *buf = '1'; return 1;
        case 'n': memcpy(buf, "1\0\n", 3); return 3;
        case 'x': memcpy(buf, "1\nX", 3); return 3;
        case '0': memcpy(buf, "0\n", 2); return 2;
        case '1': case 'c': memcpy(buf, "1\n", 2); return 2;
        default: abort();
    }
}
static long CLOSE(int i) { return sample_at(i) == 'c' ? -5 : 0; }
static void sleepms(int ms) { if (ms != 20 || ++step > 100) abort(); }
static void WRITE(int fd, const char *data, size_t n) {
    if (fd != 1 || fwrite(data, 1, n, stdout) != n) abort();
}
"""
MAIN = """
int main(int argc, char **argv) {
    if (argc != 3) abort();
    stream[0] = argv[1]; stream[1] = argv[2];
    int ok = boot_readonly();
    if (opens[0] != step + 1 || opens[1] != step + 1) abort();
    return ok ? 0 : 8;
}
"""

CASES = [
    ("1", "1", 1, "RO", "RO"),
    ("-1", "1", 2, "RO", "RO"),
    ("1", "-1", 2, "RO", "RO"),
    ("--1", "---1", 4, "RO", "RO"),
    ("-" * 100 + "1", "1", 101, "RO", "RO"),
    ("1", "-" * 101 + "1", 101, "RO", "MISSING_TIMEOUT"),
    ("-", "-", 101, "MISSING_TIMEOUT", "MISSING_TIMEOUT"),
    ("-", "0", 1, "MISSING", "WRITABLE"),
    ("0", "1", 1, "WRITABLE", "RO"),
    ("1-", "-1", 2, "DISAPPEARED", "RO"),
    ("-", "1-", 2, "MISSING", "DISAPPEARED"),
    ("10", "-", 2, "WRITABLE", "MISSING"),
    ("e", "1", 1, "EMPTY", "RO"),
    ("1", "s", 1, "RO", "INVALID"),
    ("n", "1", 1, "INVALID", "RO"),
    ("1", "x", 1, "RO", "INVALID"),
    ("o", "-", 1, "OPEN_ERRNO_40", "MISSING"),
    ("1", "r", 1, "RO", "READ_ERRNO_2"),
    ("c", "1", 1, "CLOSE_ERRNO_5", "RO"),
]


def main():
    source = (ROOT / "rootfs/native/guard.c").read_text()
    # Exclude AArch64 assembly and all real device access.
    formatter = source[source.index("static char report["):source.index("static void field(")]
    check = source[source.index("#define BOOT0_RO"):source.index("static int run(")]
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp) / "check"
        subprocess.run([os.environ.get("CC", "cc"), "-std=c11", "-Wall", "-Wextra",
                        "-Werror", "-x", "c", "-", "-o", exe],
                       input=STUBS + formatter + check + MAIN, text=True, check=True)
        for a, b, attempts, first, second in CASES:
            result = subprocess.run([exe, a, b], text=True, capture_output=True, timeout=5)
            message = f"ROCHECK try={attempts} boot0={first} boot1={second}\n"
            status = 0 if first == second == "RO" else 8
            if (result.returncode, result.stdout) != (status, message):
                raise AssertionError((a, b, result, message))
    print(f"PASS {len(CASES)} synthetic boot guard cases")


if __name__ == "__main__":
    main()
