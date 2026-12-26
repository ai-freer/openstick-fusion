# SPDX-License-Identifier: LicenseRef-MITNC-1.0
# Copyright (c) 2026 OpenStick Fusion contributors
"""Reproducible RAM image packaging, no network or hardware access."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import struct
import subprocess as sp
import tempfile
import zlib

HERE = Path(__file__).resolve().parent
RELEASE = '6.18.71-ufi-fusion2'
FUSION3S = '6.18.71-ufi-fusion3s'
CONTROL = '6.12.112-ufi-stable'
ROLES = ('rescue', 'diagnostics')
CMDLINE = b'earlycon console=ttyMSM0,115200 no_framebuffer=true rdinit=/init root=/dev/ram0 ro panic=0 raid=noautodetect'


def add_profile(parser):
    parser.add_argument('--fusion3s', action='store_const', dest='version',
                        const=FUSION3S, default=RELEASE,
                        help=f'use {FUSION3S} (default: {RELEASE})')


def filename(role, version=RELEASE):
    if role not in ROLES or version not in (RELEASE, FUSION3S):
        raise ValueError('unknown RAM image profile')
    return f'fusion-{version}-{role}.img'


def release(image):
    found = re.search(rb'Linux version ([A-Za-z0-9._+-]+) ', image)
    if not found or found[1].decode() not in (RELEASE, FUSION3S, CONTROL):
        raise ValueError('unexpected kernel release')
    return found[1].decode()


def compile_init(role, version, defines=()):
    if role not in ROLES or version not in (RELEASE, FUSION3S, CONTROL):
        raise ValueError('unrecognized build input')
    clang = os.getenv('CLANG', 'clang')
    lld = os.getenv('LLD')
    if not lld and os.uname().sysname == 'Linux':
        lld = 'ld.lld'
    if not lld:
        toolroot = sp.check_output(['rustc', '--print', 'sysroot'], text=True).strip()
        lld = str(Path(toolroot)/'lib/rustlib/aarch64-apple-darwin/bin/rust-lld')
    with tempfile.TemporaryDirectory(dir='.') as temp:
        obj, out = Path(temp)/'init.o', Path(temp)/'init'
        sp.run([clang, '-target', 'aarch64-none-linux-gnu', '-std=gnu11', '-Os',
                '-Wall', '-Wextra', '-Werror', '-Wno-unused-function', '-ffreestanding',
                '-nostdlib', '-fno-stack-protector', '-fno-builtin', '-fno-unwind-tables',
                '-fno-asynchronous-unwind-tables', '-fno-pic', '-mgeneral-regs-only',
                f'-DKERNEL_RELEASE="{version}"', *('-D'+d for d in defines),
                '-c', HERE/(role+'.c'), '-o', obj], check=True)
        flavor = ['-flavor', 'gnu'] if Path(lld).name in ('rust-lld','lld') else []
        sp.run([lld, *flavor, '-m', 'aarch64elf', '-nostdlib', '-static', '-e', '_start',
                '-s', '--build-id=none', '-z', 'noexecstack', '-z', 'max-page-size=4096',
                obj, '-o', out], check=True)
        return out.read_bytes()


def pad(blob, size):
    return blob + bytes(-len(blob) % size)


def gzip0(blob):
    enc = zlib.compressobj(9,zlib.DEFLATED,-15)
    return (bytes.fromhex('1f8b08000000000002ff') + enc.compress(blob) + enc.flush()
            + struct.pack('<II',zlib.crc32(blob),len(blob)))


def ramdisk(init, tun=None, extra=()):
    files = [('dev',0o40755,b'',0,0),('dev/console',0o20600,b'',5,1),
             ('sys',0o40755,b'',0,0),('proc',0o40555,b'',0,0),
             ('tmp',0o41777,b'',0,0),('init',0o100755,init,0,0)]
    if tun is not None:
        files.append(('tun.ko',0o100400,tun,0,0))
    files.extend(extra)
    files.append(('TRAILER!!!',0,b'',0,0))
    data = b''
    for i,(name,mode,body,major,minor) in enumerate(files,1):
        n = name.encode()+bytes(1)
        meta = (i,mode,0,0,2 if mode & 0o170000 == 0o40000 else 1,
                0,len(body),0,0,major,minor,len(n),0)
        data += pad(b'070701'+b''.join(b'%08x'%f for f in meta)+n,4)+pad(body,4)
    return gzip0(pad(data,512))


def android(kernel, dt, rd):
    if kernel[56:60]!=b'ARMd' or dt[:4]!=bytes.fromhex('d00dfeed'):
        raise ValueError('invalid Image or DTB')
    off,span = struct.unpack_from('<QQ',kernel,8)
    if not span or off+max(span,len(kernel))>=30<<20 or len(dt)>1<<20 or len(rd)>=64<<20:
        raise ValueError('LK1ST overlap')
    k = gzip0(kernel)+dt
    h = bytearray(2048)
    struct.pack_into('<8s10I',h,0,b'ANDROID!',len(k),0x80080000,len(rd),
                     0x82000000,0,0,0x81e00000,2048,0,0)
    h[64:64+len(CMDLINE)] = CMDLINE
    h[576:596] = hashlib.sha1(k+h[8:12]+rd+h[16:20]+bytes(4)).digest()
    return bytes(h)+pad(k,2048)+pad(rd,2048)


def build(folder, out, version=RELEASE):
    if not __debug__:
        raise RuntimeError('enable Python assertions')
    from verify import verify_blob
    kernel,dt,tun = [(folder/n).read_bytes() for n in ('Image','board.dtb','tun.ko')]
    if version not in (RELEASE, FUSION3S) or release(kernel)!=version:
        raise ValueError('kernel does not match selected profile (use vm.py --control for original Helio)')
    if out.resolve() == folder.resolve():
        raise ValueError('choose a separate image output directory')
    out.mkdir(parents=True,exist_ok=False)
    products = {}
    for role in ROLES:
        init = compile_init(role, version)
        blob = android(kernel,dt,ramdisk(init, tun if role=='diagnostics' else None))
        verify_blob(blob,folder,role,recompile=False,version=version)
        products[filename(role,version)] = blob
    hashes = ''
    for name,b in products.items():
        (out/name).write_bytes(b)
        hashes += hashlib.sha256(b).hexdigest()+'  '+name+'\n'
        print('BUILT',name,len(b))
    (out/'SHA256SUMS').write_text(hashes)
    print(hashes,end='')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    add_profile(parser)
    parser.add_argument('kernel_dir',type=Path)
    parser.add_argument('out_dir',type=Path)
    args = parser.parse_args()
    build(args.kernel_dir,args.out_dir,args.version)
