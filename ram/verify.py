# SPDX-License-Identifier: LicenseRef-MITNC-1.0
# Copyright (c) 2026 OpenStick Fusion contributors
"""Re-read the packed images, inspect FDT, kernel, CPIO and ELF, recompile PID 1."""
import argparse
import hashlib
import struct
import zlib
from pathlib import Path
from build import RELEASE, FUSION3S, ROLES, add_profile, compile_init, filename, release


def unpack(data,role):
    allowed = {'dev':0o40755,'dev/console':0o20600,'sys':0o40755,
               'proc':0o40555,'tmp':0o41777,'init':0o100755}
    if role=='diagnostics':
        allowed['tun.ko']=0o100400
    files={}
    pos=0
    while True:
        assert data[pos:pos+6]==b'070701'
        meta=[int(data[j:j+8],16) for j in range(pos+6,pos+110,8)]
        size,n=meta[6],meta[11]
        pos+=110
        name=data[pos:pos+n-1].decode()
        assert n>=1 and data[pos+n-1]==0 and name not in files
        pos=(pos+n+3)&~3
        body=data[pos:pos+size]
        assert len(body)==size
        pos=(pos+size+3)&~3
        if name=='TRAILER!!!':
            assert not size
            break
        assert meta[1]==allowed[name] and meta[2:4]==[0,0]
        assert meta[9:11]==([5,1] if name=='dev/console' else [0,0])
        if name not in ('init','tun.ko'):
            assert not body
        files[name]=body
    assert files.keys()==allowed.keys() and not any(data[pos:])
    return files


def check_board(dt):
    assert dt[:4]==bytes.fromhex('d00dfeed')
    size,pos,strings=struct.unpack_from('>III',dt,4)
    assert size==len(dt)
    nodes={}
    stack=[]
    while True:
        tok=struct.unpack_from('>I',dt,pos)[0]
        pos+=4
        if tok==1:
            end=dt.index(0,pos)
            stack.append(dt[pos:end].decode())
            pos=(end+4)&~3
            nodes['/'.join(stack)]={}
        elif tok==2:
            stack.pop()
        elif tok==3:
            n,idx=struct.unpack_from('>II',dt,pos)
            pos+=8
            a=strings+idx
            key=dt[a:dt.index(0,a)].decode()
            nodes['/'.join(stack)][key]=dt[pos:pos+n]
            pos=(pos+n+3)&~3
        elif tok==9:
            break
        else:
            assert tok==4
    assert not stack and nodes['']['compatible']==b'thwc,ufi001c\0qcom,msm8916\0'
    assert not nodes['/chosen'].get('bootargs')
    usb=nodes['/soc@0/usb@78d9000']
    mmc=nodes['/soc@0/mmc@7824900']
    assert usb['status']==b'okay\0' and usb['dr_mode']==b'peripheral\0'
    assert mmc['status']==b'okay\0' and 'non-removable' in mmc
    assert nodes['/soc@0/remoteproc@4080000']['status']==b'disabled\0'
    assert nodes['/soc@0/remoteproc@a204000']['status']==b'okay\0'


def split(blob):
    magic,kl,ka,rl,ra,sl,sa,ta,ps,ver,osv=struct.unpack_from('<8s10I',blob)
    assert (magic,ka,ra,sl,sa,ta,ps,ver,osv)==(b'ANDROID!',0x80080000,0x82000000,0,0,0x81e00000,2048,0,0)
    assert blob[48:64]==bytes(16) and not any(blob[596:ps])
    cmd=blob[64:576].rstrip(b'\0')
    assert cmd==b'earlycon console=ttyMSM0,115200 no_framebuffer=true rdinit=/init root=/dev/ram0 ro panic=0 raid=noautodetect'
    start=(ps+kl+ps-1)//ps*ps
    k=blob[ps:ps+kl];rd=blob[start:start+rl]
    assert not any(blob[ps+kl:start]) and not any(blob[start+rl:]) and len(blob)==start+(rl+ps-1)//ps*ps
    checksum=hashlib.sha1()
    for part in [k,rd,b'']:
        checksum.update(part)
        checksum.update(struct.pack('<I',len(part)))
    assert checksum.digest()==blob[576:596]
    dec=zlib.decompressobj(31)
    kernel=dec.decompress(k)
    assert dec.eof
    return kernel, dec.unused_data, rd, cmd.decode()


def verify_blob(blob,folder,role,recompile=True,*,version=RELEASE):
    if not __debug__:
        raise RuntimeError('enable Python assertions')
    if version not in (RELEASE, FUSION3S) or role not in ROLES:
        raise ValueError('unknown RAM image profile')
    kernel,dt,rd,cmd=split(blob)
    assert kernel==(folder/'Image').read_bytes() and dt==(folder/'board.dtb').read_bytes()
    check_board(dt)
    assert kernel[56:60]==b'ARMd' and release(kernel)==version
    off,span=struct.unpack_from('<QQ',kernel,8)
    margin=30*1024*1024-off-max(span,len(kernel))
    assert span and margin>0 and len(dt)<2<<20 and len(rd)<64<<20
    cfg=zlib.decompress(kernel[kernel.index(b'IKCFG_ST')+8:],31).decode().splitlines()
    for x in ('USB_CONFIGFS_MASS_STORAGE USB_F_MASS_STORAGE USB_CONFIGFS_ACM USB_CONFIGFS '
              'USB_CHIPIDEA_MSM USB_F_ACM USB_U_SERIAL CONFIGFS_FS MMC_BLOCK MMC_SDHCI_MSM '
              'RD_GZIP BLK_DEV_INITRD DEVTMPFS BINFMT_ELF SYSFS PROC_FS MODULES').split():
        assert 'CONFIG_'+x+'=y' in cfg, x
    assert 'CONFIG_TUN=m' in cfg and 'CONFIG_USB_DUMMY_HCD=y' not in cfg
    uz=zlib.decompressobj(31)
    files=unpack(uz.decompress(rd),role)
    assert uz.eof and not uz.unused_data
    elf=files['init']
    assert elf[:6]==b'\x7fELF\x02\x01' and struct.unpack_from('<HH',elf,16)==(2,183)
    entry,ph=struct.unpack_from('<QQ',elf,24)
    step,count=struct.unpack_from('<HH',elf,54)
    executable=False
    for j in range(count):
        kind,flags,o,va,_,sz,mem,align=struct.unpack_from('<II6Q',elf,ph+j*step)
        assert kind not in (2,3)
        if kind==1:
            assert va%4096==o%4096 and o+sz<=len(elf) and sz<=mem and flags&3!=3
            executable |= bool(flags&1 and va<=entry<va+sz)
    assert executable
    for x in [b'/dev/test-loop',b'/tmp/user',b'/tmp/media',b'/mock',b'/bin/sh',b'FIXTURE',b'dummy_hcd',b'cdc-acm']:
        assert x not in elf, x
    for x in [b'/dev/mmcblk0',b'/force_ro',b'/dev/ttyGS0',version.encode()]:
        assert x in elf, x
    if role=='diagnostics':
        assert files['tun.ko']==(folder/'tun.ko').read_bytes()
        assert b'vermagic='+version.encode()+b' ' in files['tun.ko']
        assert b'mass_storage' not in elf and b'lun.' not in elf
        for x in [b'acm.report',b'GPT_backup=',b'/dev/net/tun',b'disk_export=OFF shell=OFF']:
            assert x in elf,x
    else:
        for x in [b'acm.log',b'mass_storage.disk',b'lun.0/ro',b'lun.1/ro',b'lun.2/ro',b'EMMC-USER',b'EMMC-BOOT0',b'EMMC-BOOT1']:
            assert x in elf,x
    if recompile:
        assert elf==compile_init(role,version)
    print('PASS',role,'boot-v0 + ID + cmdline + FDT + IKCONFIG + CPIO + ELF',
          'PID1-recompile' if recompile else 'packaging', 'LK margin bytes', margin,
          'image bytes',len(blob),'ramdisk bytes',len(rd))
    return elf


def check_sha(out,version=RELEASE):
    lines=[]
    for role in ROLES:
        p=out/filename(role,version)
        lines.append(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name)
    assert lines==(out/'SHA256SUMS').read_text().splitlines()


def verify(folder,out,version=RELEASE):
    if not __debug__:
        raise RuntimeError('enable Python assertions')
    check_sha(out,version)
    inits=[verify_blob((out/filename(role,version)).read_bytes(),folder,role,version=version)
           for role in ROLES]
    assert inits[0]!=inits[1]
    print('PASS distinct PID 1 programs; identical custom Image and board.dtb; SHA-256 matches')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    add_profile(parser)
    parser.add_argument('kernel_dir',type=Path)
    parser.add_argument('out_dir',type=Path)
    args=parser.parse_args()
    verify(args.kernel_dir,args.out_dir,args.version)
