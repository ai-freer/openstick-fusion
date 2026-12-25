# SPDX-License-Identifier: LicenseRef-MITNC-1.0
# Copyright (c) 2026 OpenStick Fusion contributors
"""Assemble the Fusion Wi-Fi delta from pinned, locally supplied inputs."""
import argparse
import difflib
import hashlib
import re
import tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SUBDIR = 'drivers/net/wireless/ath/wcn36xx/'
FILES = ('main.c', 'smd.c', 'txrx.c')
DELTA = 'ab1da631b48fd06c4d0c19f195fbfd5bd1ec4eeea905e866389793710635fdc7'


def checked(root):
    inputs = []
    for line in (HERE / 'inputs.sha256').read_text().splitlines():
        digest, name = line.split()
        path = (root / name).resolve(strict=True)
        if not path.is_file():
            raise ValueError(name)
        with path.open('rb') as f:
            if hashlib.file_digest(f, 'sha256').hexdigest() != digest:
                raise ValueError('Unexpected input digest for ' + name)
        inputs.append(path)
    return inputs


def assemble(root, dest):
    source, rx, multicast = checked(root)
    dest.mkdir(parents=True, exist_ok=False)
    orig = {}
    with tarfile.open(source, 'r|xz') as t:
        for member in t:
            name = Path(member.name).name
            if name in FILES and member.name == 'linux-6.18.71/' + SUBDIR + name:
                if not member.isfile():
                    raise ValueError(name)
                orig[name] = t.extractfile(member).read().decode('utf8')
                (dest / name).write_text(orig[name])
                if len(orig) == len(FILES):
                    break
    if set(orig) != set(FILES):
        raise ValueError('Missing WCN36xx inputs')
    # These particular upstream patches use bare blank lines for some context.
    # Only accept exact, unique contexts; the final digest pins the entire delta.
    for path, names in [(rx, ['txrx.c'] * 3), (multicast, ['main.c', 'smd.c'])]:
        lines = path.read_text().splitlines()
        starts = [i+1 for i, line in enumerate(lines) if line.startswith('@@ ')]
        for start, name in zip(starts[:len(names)], names, strict=True):
            old_count = int(re.match(r'@@ -[0-9]+,([0-9]+) ', lines[start-1])[1])
            block = []
            for line in lines[start:]:
                if line.startswith(('--- ', '@@ ', '-- ')):
                    break
                block.append(line)
            before, after = ['\n'.join(line[1:] for line in block if not line.startswith(sign))
                             for sign in ('+', '-')]
            target = dest / name
            current = target.read_text()
            if before.count('\n')+1 != old_count or current.count(before) != 1:
                raise ValueError('Unexpected context in ' + name)
            target.write_text(current.replace(before, after))
    delta = ''
    for name in FILES:
        delta += ''.join(difflib.unified_diff(
            orig[name].splitlines(True), (dest / name).read_text().splitlines(True),
            'a/' + SUBDIR + name, 'b/' + SUBDIR + name))
    if hashlib.sha256(delta.encode()).hexdigest() != DELTA:
        raise ValueError('Result differs from tested patch')
    (dest / 'fusion-wifi.patch').write_text(delta)
    print('PASS Fusion2 Wi-Fi patch', DELTA)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('inputs', type=Path)
    parser.add_argument('new_directory', type=Path)
    args = parser.parse_args()
    assemble(args.inputs, args.new_directory)
