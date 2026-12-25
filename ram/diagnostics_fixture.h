// SPDX-License-Identifier: LicenseRef-MITNC-1.0
// Copyright (c) 2026 OpenStick Fusion contributors
// QEMU-only. Uses a temporary RAM file and a virtual loop device. Never compiled
// into the delivery init. No physical device paths or host disks are used.
static void fixture(void){
    if(MOUNT("tmpfs","/tmp",14)<0){field("fixture=","mount_failed");return;}
    long f=OPEN("/tmp/media",2|64|128);
    long n=OPEN("/mock",0);
    static byte b[512*12];
    if(f<0 || n<0 || READ(n,b,sizeof(b))!=sizeof(b))goto error;
    CLOSE(n);
    if(SC(46,f,NBYTES,0,0,0)<0)goto error;
    if(SC(68,f,b,512*6,0,0)!=512*6 ||
       SC(68,f,b+512*6,512*6,NBYTES-512*6,0)!=512*6)goto error;
#ifdef SHORT_DISK
    if(SC(46,f,1048576,0,0,0)<0)goto error;
#endif
    if(SC(33,-100,"/dev/test-loop",060600,7*256,0)<0)goto error;
    long fd=OPEN("/dev/test-loop",2);
    if(fd<0 || IOCTL(fd,0x4c00,f)<0)goto error;
    CLOSE(f);CLOSE(fd);fd=OPEN("/dev/test-loop",0);
    if(fd<0)goto error;
    field("fixture=","RAM_LOOP");
    storage(fd,0);CLOSE(fd);return;
error:
    field("fixture=","SETUP_FAILED");
}
