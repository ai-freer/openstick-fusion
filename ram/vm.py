# SPDX-License-Identifier: LicenseRef-MITNC-1.0
# Copyright (c) 2026 OpenStick Fusion contributors
"""QEMU virt/HVF only. No physical disks, network, USB passthrough or shared directories."""
import argparse
import os
from pathlib import Path
import re
import struct
import subprocess as sp
import tempfile
import time
import zlib
from build import add_profile, android, compile_init, CONTROL, filename, ramdisk, release, ROLES
from verify import check_sha, split, unpack

QEMU = os.getenv('QEMU','/Applications/Docker.app/Contents/MacOS/qemu-system-aarch64')
CASES = {'diagnostics':('DELIVERY','2G','GOOD','PRIMARY','SECONDARY','MIXED','LAYOUT','BOUNDS','SMALL'),
         'rescue':('DELIVERY','WRONG','WRITABLE','BADBOOT','ONE','THREE')}
USB_CASES = {'diagnostics':('USB_DIAG',),'rescue':('USB_ONE','USB_THREE')}
USB_MODULES = ('dummy_hcd.ko','cdc-acm.ko')


def launch(kernel,rd,cmd,mem,seconds):
    with tempfile.TemporaryDirectory(dir='.') as temp:
        d=Path(temp)
        dump=d/'ram'
        (d/'Image').write_bytes(kernel)
        (d/'rd').write_bytes(rd)
        args=[QEMU,'-machine','virt,gic-version=2','-cpu','host','-accel','hvf',
              '-m',str(mem),'-smp','1','-nic','none','-nodefaults','-display','none',
              '-serial','null','-monitor','stdio','-no-reboot',
              '-kernel',str(d/'Image'),'-initrd',str(d/'rd'),'-append',cmd]
        p=sp.Popen(args,stdout=sp.PIPE,stderr=sp.STDOUT,stdin=sp.PIPE)
        try:
            time.sleep(seconds)
            log=p.communicate(('pmemsave 0x40000000 0x6000000 "'+str(dump)+'"\nquit\n').encode(),timeout=20)[0]
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()
        if not dump.exists():
            raise RuntimeError(log[-400:])
        b=dump.read_bytes()
        # The original board config lacks PL011. Only use the printk area after PID1 handoff.
        a=b.index(b'Run /init as init process')
        r=b[a:a+16384]
        assert b'Kernel panic' not in r and b'RAM-RESCUE UDC bound' not in r
        return r


def make_tables(case):
 # Synthetic entries only. No real volume IDs or copied sectors.
 n=61071360;tab=bytearray(2048)
 for i,first,last in [(11,524288,526335),(12,526336,657407),(14,659456,7405534),(15,7405568,61069311)]:
  if case=='LAYOUT' and i==15:first+=8
  struct.pack_into('<16s16sQQ',tab,(i-1)*128,bytes([i])*16,bytes([i+16])*16,first,last)
 def head(primary):
  a=bytearray(512);me,other,begin=(1,n-1,2) if primary else (n-1,1,n-5)
  struct.pack_into('<8sIIIIQQQQ16sQIII',a,0,b'EFI PART',65536,92,0,0,me,other,34,n-34,b'virtual-disk-GPT',begin,16,128,zlib.crc32(tab))
  if case=='BOUNDS' and not primary:struct.pack_into('<Q',a,72,2)
  if case=='MIXED' and not primary:a[56]^=1
  struct.pack_into('<I',a,16,zlib.crc32(a[:92]))
  if case=='PRIMARY' and primary:a[16]^=1
  return a
 tail=bytearray(tab)
 if case=='SECONDARY':tail[1500]^=1
 return bytes(512)+head(True)+tab+bytes(512)+tail+head(False)


def fixture(role,case,version,rd,usb):
    opts=[]
    extra=[]
    tun=None
    if role=='diagnostics':
        opts=['TEST_DISK']
        if case=='SMALL':
            opts.append('SHORT_DISK')
        tun=unpack(zlib.decompress(rd,31),role)['tun.ko']
        if case=='USB_DIAG':
            opts=['USB_DIAG']
        else:
            extra.append(('mock',0o100400,make_tables(case),0,0))
    else:
        opts=['FIXTURE',case.removeprefix('USB_')]
        if case.startswith('USB_'):
            opts.append('USB_MOCK')
    if case.startswith('USB_'):
        for name in USB_MODULES:
            data=(usb/name).read_bytes()
            assert b'vermagic='+version.encode()+b' ' in data
            extra.append((name,0o100400,data,0,0))
    return ramdisk(compile_init(role,version,opts),tun,extra)


def check_diagnostics(r,case,mem,version):
    assert b'HELIO RAM INIT START' in r
    if case=='USB_DIAG':
        print([s.decode() for s in re.findall(rb'[ -~]{6,}',r) if s.startswith((b'FIXTURE',b'usb ',b'cdc_acm',b'/dummy',b'/cdc-'))],flush=True)
        assert b'FIXTURE host ACM matches report and no disk' in r
    index=r.index(b'BEGIN HELIO',r.index(b'HELIO RAM STATUS'))
    report=r[index:r.index(b'END HELIO',index)+9].replace(b'\r',b'').decode()
    print(report,flush=True)
    for tag in ('kernel='+version,'ACM_config=OK','TUN=GETFEATURES_OK',
                ('UDC=BOUND' if case=='USB_DIAG' else 'UDC=NOT_BOUND'),'WiFi=NOT_STARTED','disk_export=OFF shell=OFF'):
        assert tag in report,tag
    if case in ('DELIVERY','2G','USB_DIAG'):
        assert 'board=OTHER' in report and 'storage=SKIP_NOT_UFI' in report and 'GPT_' not in report
        assert 'DT_memory_MiB='+str(mem) in report
    else:
        assert 'fixture=RAM_LOOP' in report
        if case=='SMALL':
            assert 'storage=SIZE_MISMATCH' in report and 'GPT_' not in report
        else:
            assert 'storage=READ_ONLY' in report
            assert 'GPT_primary='+('FAIL' if case=='PRIMARY' else 'OK') in report
            assert 'GPT_backup='+('FAIL' if case in ('SECONDARY','BOUNDS') else 'OK') in report
            if case in ('GOOD','LAYOUT'):
                assert 'GPT_pair=OK' in report
                assert 'layout_p11_p12_p14_p15='+('OK' if case=='GOOD' else 'MISMATCH') in report
            else:
                assert 'GPT_pair=FAIL' in report and 'layout_' not in report


def check_rescue(r,case,version):
    lines=[s.decode() for s in re.findall(rb'[ -~]{5,}',r) if s.startswith(
           (b'RAM-RESCUE',b'FIXTURE',b'BLKRO',b'invalid',b'/sys/',b'/dev/',b'/cdc',b'/dummy',b'fixture',
            b'usb ',b'sd ',b'cdc_acm',b'missing',b'unexpected'))]
    print(lines,flush=True)
    assert b'RAM-RESCUE init online '+version.encode() in r
    expected={'DELIVERY':b'/sys/firmware/devicetree/base/compatible',
              'WRONG':b'invalid block capacity','WRITABLE':b'BLKROGET failed','BADBOOT':b'BLKROGET failed',
              'ONE':b'FIXTURE pass: one RO LUN','THREE':b'FIXTURE pass: three RO LUNs',
              'USB_ONE':b'FIXTURE pass: USB host RO and ACM','USB_THREE':b'FIXTURE pass: USB host RO and ACM'}[case]
    success=case in ('ONE','THREE','USB_ONE','USB_THREE')
    if version==CONTROL and success:
        success=False
        expected=b'/sys/kernel/config/usb_gadget/rescue/functions/mass_storage.disk'
        print('CONTROL expected rejection: no mass_storage in original Helio')
    assert expected in r,expected
    assert (b'RAM-RESCUE configfs RO verified' in r)==success
    assert (b'RAM-RESCUE STOP before USB bind' in r)!=success
    if case.startswith('USB_'):
        assert b'FIXTURE bound mock USB' in r
        assert b'FIXTURE USB host USER first+last RO' in r
        assert r.count(b'FIXTURE synthetic O_RDWR refused EROFS')==(1 if case=='USB_ONE' else 3)
        for area in [b'BOOT0',b'BOOT1']:
            assert (b'FIXTURE USB host '+area+b' first+last RO' in r)==(case=='USB_THREE')


def control_image(folder,role):
    k,dt,tun=[(folder/n).read_bytes() for n in ('Image','board.dtb','tun.ko')]
    assert release(k)==CONTROL
    init=compile_init(role,CONTROL)
    return android(k,dt,ramdisk(init,tun if role=='diagnostics' else None))


def plan_cases(args):
    if args.control and args.usb:
        raise ValueError('--control and --usb cannot be combined')
    plan={}
    for role in ROLES:
        available=CASES[role]+(USB_CASES[role] if args.usb else ())
        plan[role]=[case for case in available if args.only is None or case in args.only]
    selected={case for cases in plan.values() for case in cases}
    missing=set(args.only or ())-selected
    if missing:
        raise ValueError('unavailable cases: '+', '.join(sorted(missing))+
                         ' (USB cases require --usb and cannot use --control)')
    if not selected:
        raise ValueError('no VM cases selected')
    if any(case.startswith('USB_') for case in selected):
        for name in USB_MODULES:
            if not (args.usb/name).is_file():
                raise ValueError('missing --usb module: '+name)
    return plan


def run_cases(args,plan,passed):
    if not args.control:
        check_sha(args.folder,args.version)
    for role,cases in plan.items():
        if not cases:
            continue
        blob=control_image(args.folder,role) if args.control else (args.folder/filename(role,args.version)).read_bytes()
        k,dt,original,cmd=split(blob)
        version=release(k)
        assert version==(CONTROL if args.control else args.version)
        for case in cases:
            mem=2048 if case=='2G' else 256
            print('TEST',version,role,case,mem,'MiB',flush=True)
            rd=original if case in ('DELIVERY','2G') else fixture(role,case,version,original,args.usb)
            r=launch(k,rd,cmd,mem,15 if case.startswith('USB_') else 3)
            if role=='rescue':
                check_rescue(r,case,version)
            else:
                check_diagnostics(r,case,mem,version)
            passed[role]+=1
            print('PASS',version,role,case,mem,flush=True)


def run(args):
    if not __debug__:
        raise RuntimeError('enable Python assertions')
    try:
        plan=plan_cases(args)
    except ValueError as error:
        raise SystemExit(str(error))
    planned={role:len(cases) for role,cases in plan.items()}
    passed={role:0 for role in plan}
    total=sum(planned.values())
    print('PLAN',total,*(f'{r}={planned[r]}' for r in plan),flush=True)
    try:
        run_cases(args,plan,passed)
    finally:
        print('SUMMARY',f'passed={sum(passed.values())}/{total}',
              *(f'{r}={passed[r]}/{planned[r]}' for r in plan),flush=True)
    if passed!=planned:
        raise RuntimeError('incomplete VM run')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path,help='image output directory or original kernel dir for --control')
    parser.add_argument('--usb',type=Path,help='directory with same-build dummy_hcd.ko and cdc-acm.ko')
    profile=parser.add_mutually_exclusive_group()
    add_profile(profile)
    profile.add_argument('--control',action='store_true',help='test original kernel failure in memory only')
    choices={case for role in ROLES for case in CASES[role]+USB_CASES[role]}
    parser.add_argument('--only',nargs='+',action='extend',choices=sorted(choices),
                        help='run selected cases for all matching roles; USB cases require --usb')
    run(parser.parse_args())
