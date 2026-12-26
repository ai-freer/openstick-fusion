# SPDX-License-Identifier: LicenseRef-MITNC-1.0
# Copyright (c) 2026 OpenStick Fusion contributors
"""Receive a Diagnostics frame on an explicitly selected Mac ACM port. No commands sent."""
import argparse
import os
import re
import select
import stat
import sys
import termios
import time
import tty

RELEASE = '6.18.71-ufi-fusion2'
FUSION3S = '6.18.71-ufi-fusion3s'
EXPECTED = {
    'board': 'thwc,ufi001c', 'DT_memory_MiB': '2048',
    'MPSS': 'DISABLED', 'WCNSS_DT': 'ENABLED', 'WiFi': 'NOT_STARTED',
    'TUN': 'GETFEATURES_OK', 'ACM_config': 'OK', 'UDC': 'BOUND',
    'disk_export': 'OFF', 'shell': 'OFF',
}
MEDIA = {
    'bytes': '31268536320', 'sector': '512', 'storage': 'READ_ONLY',
    'GPT_primary': 'OK', 'GPT_backup': 'OK', 'GPT_pair': 'OK',
    'layout_p11_p12_p14_p15': 'OK', 'boot0_ro': 'YES', 'boot1_ro': 'YES',
}


class ReportMismatch(ValueError):
    """A complete frame failed the single-board diagnostic profile."""


def ready(report, *, fusion3s=False):
    """Only a valid, transient WAIT_MMC report may defer the verdict."""
    fields = {}
    for token in report.split():
        key, sep, value = token.partition('=')
        if not sep or not key or not value or key in fields or '=' in value:
            raise ReportMismatch('Malformed or duplicate field')
        fields[key] = value
    # Linux MemTotal can vary with reservations. The DT gives installed memory.
    total = fields.pop('MemTotal_KiB', '')
    if not total.isdecimal() or not 0 < int(total) <= 2048 * 1024:
        raise ReportMismatch('Missing or invalid MemTotal_KiB')
    waiting = fields.get('storage') == 'WAIT_MMC'
    expected = EXPECTED | {'kernel': FUSION3S if fusion3s else RELEASE}
    expected.update({'storage': 'WAIT_MMC'} if waiting else MEDIA)
    failures = [key for key, value in expected.items() if fields.get(key) != value]
    if failures:
        raise ReportMismatch('Missing or unexpected values for ' + ', '.join(failures))
    if fields.keys() != expected.keys():
        raise ReportMismatch('Unexpected field')
    return not waiting


def receive(fd, timeout=16, *, strict=False, fusion3s=False):
    version = FUSION3S if fusion3s else RELEASE
    saved = termios.tcgetattr(fd)
    try:
        tty.setraw(fd, termios.TCSANOW)
        stop = time.monotonic() + timeout
        data = b''
        while (remaining := stop - time.monotonic()) > 0:
            if not select.select([fd], [], [], remaining)[0]:
                break
            piece = os.read(fd, 2048)
            if not piece:
                raise RuntimeError('USB serial port disconnected')
            # The gadget writes CRLF. A TTY with ONLCR can add a second CR.
            # Normalize only at the line boundary, including split reads.
            data = re.sub(rb'\r+\n', b'\n', (data + piece)[-8192:])
            # Consume frames once, in order, even when several arrive in one read.
            while b'\nEND HELIO\n' in data:
                block, _, data = data.partition(b'\nEND HELIO\n')
                _, start, body = block.rpartition(b'BEGIN HELIO\n')
                if not start:
                    continue
                if not re.fullmatch(rb'[A-Za-z0-9_= .,/+\n-]{1,1800}', body):
                    if strict:
                        raise ReportMismatch('Invalid frame body')
                    continue
                report = body.decode('ascii')
                lines = report.splitlines()
                if 'kernel=' + version not in lines or 'disk_export=OFF shell=OFF' not in lines:
                    if strict:
                        raise ReportMismatch('Unrecognized kernel or unsafe export/shell status')
                    continue
                if not strict or ready(report, fusion3s=fusion3s):
                    return report
        raise TimeoutError('Timed out waiting for a compatible report or MMC readiness')
    finally:
        try:
            termios.tcsetattr(fd, termios.TCSANOW, saved)
        except termios.error:
            pass


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, epilog=(
        'Exit 0 means a compatible frame was received, or the profile matched with --strict. '
        'Exit 1: timeout or I/O error. Exit 2: usage. Exit 3: strict check failed. '
        'Neither mode verifies device identity or safe recovery.'))
    parser.add_argument('device', help='verified /dev/cu.usbmodem… port')
    parser.add_argument('--fusion3s', action='store_true',
                        help=f'expect RAM Diagnostics for {FUSION3S} (default: {RELEASE})')
    parser.add_argument('--strict', action='store_true',
                        help='require the tested board profile and wait for MMC (24 s total)')
    args = parser.parse_args(argv)
    if not re.fullmatch(r'/dev/cu\.usbmodem[A-Za-z0-9._-]+', args.device):
        parser.error('Select an explicit Mac ACM port under /dev/cu.usbmodem')
    try:
        fd = os.open(args.device, os.O_RDONLY | os.O_NONBLOCK | os.O_NOCTTY | os.O_NOFOLLOW)
        try:
            if not stat.S_ISCHR(os.fstat(fd).st_mode) or not os.isatty(fd):
                parser.error('Expected a serial character device')
            report = receive(fd, 24 if args.strict else 16, strict=args.strict,
                             fusion3s=args.fusion3s)
        finally:
            os.close(fd)
    except ReportMismatch as error:
        print('Diagnostics profile mismatch:', error, file=sys.stderr)
        return 3
    except (OSError, termios.error, RuntimeError) as error:
        print('Serial read failed:', error, file=sys.stderr)
        return 1
    print(report)
    print('Diagnostics profile matched.' if args.strict else
          'Frame received only. Health unchecked. 仅表示收到报告，未判定诊断通过。', file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main())
