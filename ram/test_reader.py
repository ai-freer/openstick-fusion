# SPDX-License-Identifier: LicenseRef-MITNC-1.0
# Copyright (c) 2026 OpenStick Fusion contributors
"""Synthetic PTY tests only. No physical device or network connections."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
import os
from pathlib import Path
import pty
import select
import termios
import threading
import time
from unittest.mock import patch

from read_status import FUSION3S, RELEASE, ReportMismatch, main, ready, receive

if not __debug__:
    raise RuntimeError('enable Python assertions')

# Match diagnostics.c on the wire, using the historical single-board measurements.
observed = json.loads((Path(__file__).resolve().parents[1] / 'evidence/hardware.json').read_text())['diagnostics']
base = ''.join(f'{key}={value}\n' for key, value in observed.items()) + 'disk_export=OFF shell=OFF'
assert ready(base)
for key in observed:
    try:
        ready(base.replace(f'{key}={observed[key]}\n', ''))
    except ReportMismatch:
        continue
    raise AssertionError('accepted absent ' + key)
prefix = ''.join(f'{k}={observed[k]}\n' for k in (
    'kernel', 'board', 'MemTotal_KiB', 'DT_memory_MiB', 'MPSS', 'WCNSS_DT', 'WiFi', 'TUN', 'ACM_config'
)) + 'disk_export=OFF shell=OFF\n'
media = 'bytes={bytes} sector={sector}\n'.format(**observed)
media += ''.join(f'{k}={observed[k]}\n' for k in (
    'storage', 'GPT_primary', 'GPT_backup', 'GPT_pair', 'layout_p11_p12_p14_p15', 'boot0_ro', 'boot1_ro'
))
good = prefix + media + 'UDC=BOUND'
wait = prefix + 'storage=WAIT_MMC\nUDC=BOUND'
assert ready(good) and not ready(wait)


def frame(report):
    return ('BEGIN HELIO\n' + report + '\nEND HELIO\n').replace('\n', '\r\n').encode()


def check(name, pieces, expected, *, strict=False, cli=False, fusion3s=False):
    master, slave = pty.openpty()
    saved = termios.tcgetattr(slave)
    sent = []

    def send():
        # Wait for the receiver to disable echo before sending. Sleeping a
        # fixed interval can feed the frame back to the master under load.
        deadline = time.monotonic() + 2
        while termios.tcgetattr(slave)[3] & (termios.ECHO | termios.ICANON):
            if time.monotonic() >= deadline:
                return
            time.sleep(.002)
        for index, piece in enumerate(pieces):
            if index:
                time.sleep(.02)
            sent.append(os.write(master, piece))

    worker = threading.Thread(target=send)
    worker.start()
    try:
        if cli:
            out, err = io.StringIO(), io.StringIO()
            # Supply a duplicate of the PTY instead of opening the requested path.
            with patch('read_status.os.open', return_value=os.dup(slave)) as opened, \
                    redirect_stdout(out), redirect_stderr(err):
                options = (['--strict'] if strict else []) + (['--fusion3s'] if fusion3s else [])
                code = main(options + ['/dev/cu.usbmodemTEST'])
            flags = opened.call_args.args[1]
            assert flags & os.O_ACCMODE == os.O_RDONLY and flags & os.O_NOFOLLOW
            assert code == expected and bool(out.getvalue()) == (code == 0), name
            assert ('profile matched' if strict and not code else
                    'profile mismatch' if code else 'Health unchecked') in err.getvalue()
        else:
            try:
                result = receive(slave, .45, strict=strict, fusion3s=fusion3s)
            except (TimeoutError, ReportMismatch) as error:
                assert type(error) is expected, name
            else:
                assert result == expected, name
        worker.join()
        assert sent == [len(piece) for piece in pieces], name
        restored = termios.tcgetattr(slave)
        # macOS may set PENDIN while restoring canonical input.
        for settings in (saved, restored):
            settings[3] &= ~getattr(termios, 'PENDIN', 0)
        assert restored == saved, name
        assert not select.select([master], [], [], 0)[0], name
    finally:
        worker.join()
        os.close(master)
        os.close(slave)
    print('PASS Mac PTY', name)


short = 'kernel=6.18.71-ufi-fusion2\ndisk_export=OFF shell=OFF'
check('fragmented', [b'fragment\r\n' + frame(short)[:12], frame(short)[12:]], short)
check('incomplete', [frame(short)[:-12]], TimeoutError)
check('old-kernel', [frame(short.replace('6.18.71-ufi-fusion2', '6.12.112-ufi-stable'))], TimeoutError)
check('disk-active', [frame(short.replace('export=OFF', 'export=ON'))], TimeoutError)
check('strict READ_ONLY', [frame(good)], 0, strict=True, cli=True)
check('strict WAIT_MMC timeout', [frame(wait)], TimeoutError, strict=True)
check('strict WAIT_MMC then ready', [frame(wait), frame(good)], good, strict=True)
check('strict WAIT_MMC then absent', [frame(wait), frame(wait.replace('WAIT_MMC', 'NO_MMC'))],
      ReportMismatch, strict=True)
check('strict coalesced', [frame(wait) + frame(good)], good, strict=True)
good3s = good.replace(RELEASE, FUSION3S)
wait3s = wait.replace(RELEASE, FUSION3S)
check('strict Fusion3s', [frame(wait3s), frame(good3s)], 0, strict=True, cli=True, fusion3s=True)
check('strict Fusion3s GPT failure', [frame(good3s.replace('GPT_pair=OK', 'GPT_pair=FAIL'))],
      3, strict=True, cli=True, fusion3s=True)
check('strict Fusion3s rejects Fusion2', [frame(good)], 3, strict=True, cli=True, fusion3s=True)
check('strict Fusion2 rejects Fusion3s', [frame(good3s)], 3, strict=True, cli=True)
check('raw Fusion3s skips Fusion2', [frame(good) + frame(good3s)], good3s, fusion3s=True)
check('raw Fusion2 skips Fusion3s', [frame(good3s) + frame(good)], good)
double_cr = frame(good).replace(b'\r\n', b'\r\r\n')
split = double_cr.index(b'\r') + 1
for strict in (False, True):
    check('split double CR ' + str(strict), [double_cr[:split], double_cr[split:]], good, strict=strict)
check('raw WAIT_MMC', [frame(wait)], wait)
check('raw READ_ONLY', [frame(good)], good)
for state in ['NO_MMC', 'RO_FAILED', 'SIZE_MISMATCH']:
    message = wait.replace('WAIT_MMC', state)
    check('raw ' + state, [frame(message)], message)
    check('strict ' + state, [frame(message)], 3, strict=True, cli=True)
check('raw CLI failure frame', [frame(wait.replace('WAIT_MMC', 'NO_MMC'))], 0, cli=True)
for name, report in {
    'missing': short,
    'duplicate': good + '\nGPT_pair=OK',
    'contradiction': good + '\nstorage=NO_MMC',
    'unsafe shell': good + '\nshell=ON',
    'unsafe export': good.replace('export=OFF', 'export=ON'),
    'unknown': good + '\nunexpected=OK',
    'invalid memory': good.replace('MemTotal_KiB=' + observed['MemTotal_KiB'], 'MemTotal_KiB=0'),
    'wrong board': good.replace('thwc,ufi001c', 'OTHER'),
    'stray CR': good.replace('READ_ONLY', 'READ\r_ONLY'),
    'geometry': good.replace('sector=512', 'sector=4096'),
    'TUN': good.replace('GETFEATURES_OK', 'CHECK_FAILED'),
    'boot RO': good.replace('boot0_ro=YES', 'boot0_ro=UNKNOWN'),
    'layout': good.replace('p14_p15=OK', 'p14_p15=MISMATCH'),
    'GPT': good.replace('GPT_primary=OK', 'GPT_primary=FAIL'),
}.items():
    check('strict ' + name, [frame(report)], ReportMismatch, strict=True)

with redirect_stderr(io.StringIO()), patch('read_status.os.open', side_effect=OSError) as opened:
    try:
        main(['--strict', 'invalid-port'])
    except SystemExit as error:
        assert error.code == 2
    else:
        raise AssertionError('accepted invalid port')
    opened.assert_not_called()
    assert main(['--strict', '/dev/cu.usbmodemTEST']) == 1
    opened.assert_called_once()
print('PASS CLI invalid path and I/O error')
