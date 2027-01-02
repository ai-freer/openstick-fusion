# SPDX-License-Identifier: LicenseRef-MITNC-1.0
# Copyright (c) 2027 OpenStick Fusion contributors
"""Exercise the native helpers with synthetic syscalls and an offline config."""
from pathlib import Path
import subprocess as sp
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
TX = (ROOT / 'rootfs/native/tx.c').read_text()
BUILD = (ROOT / 'kernel/build.sh').read_text()

# Replace only the AArch64 syscall bridge. No actual timer, serial I/O or close.
STUB = r'''
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static int fail;
static long sc(long n, long a, long b, long c, long d) {
    printf("%ld ", n);
    switch (n) {
    case READ:
        assert(a == 0 && c == 256);
        memcpy((void *)b, "msg", 3);
        return fail == READ ? 0 : 3;
    case OPENAT:
        assert(a == -100 && !strcmp((char *)b, "/dev/ttyGS0") && (c & 2048));
        return fail == OPENAT ? -1 : 7;
    case RT_SIGACTION:
        assert(a == ALRM && b && !c && d == 8);
        break;
    case RT_SIGPROCMASK:
        assert(a == 1 && *(word *)b == (1UL << (ALRM - 1)) && d == 8);
        break;
    case SETITIMER: {
        long v[4];
        memcpy(v, (void *)b, sizeof(v));
        assert(!a && !v[0] && v[1] == 200000 && !v[2] && v[3] == 200000);
        break;
    }
    case WRITE:
        assert(a == 7 && c == 3 && !memcmp((void *)b, "msg", 3));
        break;
    case CLOSE:
#ifdef CLOSE_ONLY
        assert(a == 3);
#else
        assert(a == 7);
#endif
        break;
    case EXIT:
        printf("status=%ld", a);
        exit(0);
    default: abort();
    }
    return fail == n ? -1 : 0;
}
'''
MAIN = r'''
int main(int argc, char **argv) {
    assert(argc == 2);
    fail = atoi(argv[1]);
    reporter();
}
'''


class NativeTests(unittest.TestCase):
    def test_tx(self):
        source = TX[:TX.index('static long sc(')] + STUB + TX[TX.index('static void interrupt('):]
        source = source.replace('void _start(void)', 'void reporter(void)') + MAIN
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / 'test'
            for close_only in (False, True):
                flags = ['-DCLOSE_ONLY'] if close_only else []
                sp.run(['cc', '-std=c11', '-Wall', '-Werror', *flags, '-x', 'c', '-', '-o', exe],
                       input=source, text=True, check=True)
                prefix = [] if close_only else [63, 56]
                suffix = [57, 93] if close_only else [64, 57, 93]
                cases = {0: [134, 135, 103], 57: [134, 135, 103],
                         134: [134], 135: [134, 135], 103: [134, 135, 103]}
                if not close_only:
                    cases.update({63: [], 56: [], 64: [134, 135, 103]})
                for fail, timer in cases.items():
                    with self.subTest(close_only=close_only, fail=fail):
                        expected = prefix + timer + suffix
                        if fail in (63, 56):
                            expected = [63, 93] if fail == 63 else [63, 56, 93]
                        out = sp.check_output([exe, str(fail)], text=True, timeout=5)
                        code = int(fail in (134, 135, 103))
                        self.assertEqual(out.split(), [*map(str, expected), f'status={code}'])

    def test_kernel_options(self):
        # Stop before compilation. Exercise the real option parser and copy step.
        parse = BUILD[:BUILD.index('[ "$(uname -sm)"')]
        copy = BUILD[BUILD.index('if [ "$profile" = fusion3s ]; then\n    if'):BUILD.index('make olddefconfig')]
        with tempfile.TemporaryDirectory() as tmp:
            for args, profile, enable in [([], 'fusion', False), (['--fusion3s'], 'fusion3s', False),
                                         (['--fusion3s', '--pstore-console'], 'fusion3s', True)]:
                sp.run(['sh', '-c', parse + 'here=$1\n' + copy, 'test', *args, ROOT/'kernel', 'out'],
                       cwd=tmp, check=True)
                baseline = (ROOT / 'kernel' / (profile+'.config')).read_bytes()
                expected = baseline.replace(b'# CONFIG_PSTORE_CONSOLE is not set',
                                            b'CONFIG_PSTORE_CONSOLE=y') if enable else baseline
                self.assertEqual((Path(tmp)/'.config').read_bytes(), expected)
                self.assertEqual(b'CONFIG_PSTORE_CONSOLE=y\n' in expected, enable)
            bad = sp.run(['sh', '-c', parse, 'test', '--pstore-console', 'inputs', 'out'],
                         cwd=tmp, capture_output=True)
            self.assertEqual(bad.returncode, 2)


if __name__ == '__main__':
    unittest.main()
