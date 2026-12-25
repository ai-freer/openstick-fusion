// SPDX-License-Identifier: LicenseRef-MITNC-1.0
// Copyright (c) 2026 OpenStick Fusion contributors
// Only linked into the QEMU test fixture, never into the rescue image.
#ifdef USB_MOCK
#include "usbhost.h"
#endif
static void loop1(const char *dev,const char *file,int index,U bytes){
 long fd=OPEN(file,2|64|128);
 if(fd<0||S(46,fd,bytes,0,0,0)<0)stop("fixture truncate failed");
#ifdef USB_MOCK
 mark(fd,index,bytes);
#endif
 if(S(33,-100,dev,060600,7*256+index,0)<0)stop("fixture mknod failed");
 long b=OPEN(dev,2);
 if(b<0||IO(b,0x4c00,fd)<0)stop("fixture loop attach failed");
 CLOSE(b);CLOSE(fd);
}
static void rescue(void){
 setup();
 mount1("tmpfs","/tmp",14);
 loop1(DISK,"/tmp/user",0,SIZE);
 loop1(DISK "boot0","/tmp/b0",1,4194304);
 loop1(DISK "boot1","/tmp/b1",2,4194304);
 logline("FIXTURE 3 sparse loops online");
#ifdef WRONG
 check_disk(DISK,SIZE-512,1);
#elif defined(WRITABLE)
 check_disk(DISK,SIZE,0);
#elif defined(ONE)
 check_disk(DISK,SIZE,1);
 gadget(0);
 logline("FIXTURE pass: one RO LUN");
#ifdef USB_MOCK
 test_usb(0);
#endif
#elif defined(BADBOOT)
 check_disk(DISK,SIZE,1);check_disk(DISK "boot0",0,1);check_disk(DISK "boot1",0,0);
#else
 check_disk(DISK,SIZE,1);
 check_disk(DISK "boot0",0,1);check_disk(DISK "boot1",0,1);
 gadget(2);
 if(discover())stop("unexpected real USB device");
 logline("FIXTURE pass: three RO LUNs");
#ifdef USB_MOCK
 test_usb(1);
#endif
#endif
 idle();
}
