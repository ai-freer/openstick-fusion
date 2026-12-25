// SPDX-License-Identifier: LicenseRef-MITNC-1.0
// Copyright (c) 2026 OpenStick Fusion contributors
// UFI001C RAM Rescue. Freestanding AArch64 Linux PID 1. No shell, no network.
// All open() calls for storage use O_RDONLY. Never mount the backing filesystems.
typedef unsigned long U;
typedef unsigned char B;
static long call(long nr,long x,long y,long z,long w,long a) {
 register long n asm("x8")=nr, r asm("x0")=x, s asm("x1")=y, t asm("x2")=z,
               u asm("x3")=w, v asm("x4")=a;
 asm volatile("svc 0":"+r"(r):"r"(n),"r"(s),"r"(t),"r"(u),"r"(v):"memory","cc");
 return r;
}
#define S(n,x,y,z,w,a) call(n,(long)(x),(long)(y),(long)(z),(long)(w),(long)(a))
#define OPEN(p,f) S(56,-100,p,f,0,0)
#define CLOSE(f) S(57,f,0,0,0,0)
#define IO(f,n,a) S(29,f,n,a,0,0)
#define RD(f,p,n) S(63,f,p,n,0,0)
#define WR(f,p,n) S(64,f,p,n,0,0)
#ifdef FIXTURE
#define DISK "/dev/fixture"
#else
#define DISK "/dev/mmcblk0"
#endif
#define CFG "/sys/kernel/config/usb_gadget/rescue"
#define MASS CFG "/functions/mass_storage.disk"
#define ACM CFG "/functions/acm.log"
#define CONF CFG "/configs/c.1"
#define L0 MASS "/lun.0"
#define L1 MASS "/lun.1"
#define L2 MASS "/lun.2"
#include "board.h"
#define SIZE USER_BYTES
static U len(const char *s){U n=0;while(s[n])n++;return n;}
static int eq(const char *a,const char *b){while(*a && *a==*b){a++;b++;}return *a==*b;}
static void pause_ms(long ms){long t[2]={ms/1000,ms%1000*1000000};S(101,t,0,0,0,0);}
static void logline(const char *s){
 long fd=OPEN("/dev/kmsg",1|2048);
 if(fd>=0){WR(fd,s,len(s));CLOSE(fd);}
}
static void idle(void) __attribute__((noreturn));
static void idle(void){for(;;)pause_ms(30000);}
static void stop(const char *why) __attribute__((noreturn));
static void stop(const char *why){logline("RAM-RESCUE STOP before USB bind");logline(why);idle();}
static void mkdir1(const char *p){if(S(34,-100,p,0755,0,0)<0)stop(p);}
static void mount1(const char *fs,const char *p,long flags){if(S(40,fs,p,fs,flags,0)<0)stop(p);}
static int exists(const char *p){long f=OPEN(p,0);if(f<0)return 0;CLOSE(f);return 1;}
static void put(const char *p,const char *s){
 long f=OPEN(p,1);if(f<0)stop(p);
 if(WR(f,s,len(s))!=(long)len(s))stop(p);
 CLOSE(f);
}
static void expect(const char *p,const char *s){
 char buf[256];long f=OPEN(p,0);if(f<0)stop(p);
 long n=RD(f,buf,sizeof(buf)-1);CLOSE(f);if(n<1)stop(p);
 if(buf[n-1]=='\n')n--;buf[n]=0;if(!eq(buf,s))stop(p);
}
static void link1(const char *p,const char *target){if(S(36,p,-100,target,0,0)<0)stop(target);}
static void check_disk(const char *p,U size,int set){
 long f=OPEN(p,0);if(f<0)stop(p);
 int one=1,ro=0,sector=0;U bytes=0;
 if(IO(f,0x80081272,&bytes)<0 || !bytes || (size && bytes!=size))stop("invalid block capacity");
 if(IO(f,0x1268,&sector)<0 || sector!=512)stop("invalid logical sector");
 if(set && IO(f,0x125d,&one)<0)stop("BLKROSET failed");
 if(IO(f,0x125e,&ro)<0 || ro!=1)stop("BLKROGET failed");
 CLOSE(f);
}
static void lun(const char *p,const char *ro,const char *file,const char *rem){
 put(ro,"1");expect(ro,"1");put(rem,"0");put(file,p);
 expect(ro,"1");expect(file,p);
}
struct entry{U ino,off;unsigned short rec;B type;char name[];};
static char udc[128];
static int discover(void){
 B buf[2048] __attribute__((aligned(8)));long f=OPEN("/sys/class/udc",0);
 if(f<0)return 0;
 int count=0;long n;
 while((n=S(61,f,buf,sizeof(buf),0,0))>0){
  for(long i=0;i<n;){
   struct entry *e=(void *)(buf+i);
   if(!e->rec||i+e->rec>n)stop("bad UDC directory");
   if(e->name[0]!='.'){
    U j=len(e->name);if(j>=sizeof(udc)||++count>1)stop("ambiguous UDC");
    do{udc[j]=e->name[j];}while(j--);
   }
   i+=e->rec;
  }
 }
 CLOSE(f);if(n<0)stop("cannot enumerate UDC");return count;
}
static void setup(void){
 mount1("devtmpfs","/dev",2); // nosuid, devices needed
 mount1("sysfs","/sys",14);
 mount1("proc","/proc",14);
 expect("/proc/sys/kernel/osrelease",KERNEL_RELEASE);
 logline("RAM-RESCUE init online " KERNEL_RELEASE);
 mount1("configfs","/sys/kernel/config",14);
}
static void gadget(int boots){
 mkdir1(CFG);put(CFG "/idVendor","0x1d6b");put(CFG "/idProduct","0x0104");
 put(CFG "/bDeviceClass","0xef");put(CFG "/bDeviceSubClass","0x02");put(CFG "/bDeviceProtocol","0x01");
 mkdir1(CFG "/strings/0x409");
 put(CFG "/strings/0x409/manufacturer","OpenStick Lab");
 put(CFG "/strings/0x409/product","UFI001C Fusion 618 Rescue RO");
 put(CFG "/strings/0x409/serialnumber","FUSIONRO618");
 mkdir1(CONF);put(CONF "/MaxPower","500");mkdir1(CONF "/strings/0x409");
 put(CONF "/strings/0x409/configuration","Read-only eMMC + status");
 mkdir1(MASS);put(L0 "/inquiry_string","OpenStikEMMC-USER       0001");
  lun(DISK,L0 "/ro",L0 "/file",L0 "/removable");
 if(boots){
  mkdir1(L1);put(L1 "/inquiry_string","OpenStikEMMC-BOOT0      0001");
  lun(DISK "boot0",L1 "/ro",L1 "/file",L1 "/removable");
  mkdir1(L2);put(L2 "/inquiry_string","OpenStikEMMC-BOOT1      0001");
  lun(DISK "boot1",L2 "/ro",L2 "/file",L2 "/removable");
 }
 mkdir1(ACM);link1(MASS,CONF "/mass_storage.disk");link1(ACM,CONF "/acm.log");
 check_disk(DISK,SIZE,0);expect(L0 "/ro","1");
 if(boots){
  check_disk(DISK "boot0",0,0);check_disk(DISK "boot1",0,0);
  expect(L1 "/ro","1");expect(L2 "/ro","1");
 }
 logline("RAM-RESCUE configfs RO verified");
}
#ifndef FIXTURE
static void rescue(void){
 setup();
 expect("/sys/firmware/devicetree/base/compatible","thwc,ufi001c");
 for(int i=0;i<300 && !exists(DISK);i++)pause_ms(100);
 expect("/sys/class/block/mmcblk0/device/type","MMC");
 check_disk(DISK,SIZE,1);
 // Apply runtime MMC force_ro in addition to the generic block read-only state.
 put("/sys/class/block/mmcblk0/force_ro","1");
 expect("/sys/class/block/mmcblk0/ro","1");
 for(int i=0;i<50 && (!exists(DISK "boot0")||!exists(DISK "boot1"));i++)pause_ms(100);
 int boots=exists(DISK "boot0")+exists(DISK "boot1");
 if(boots==1)stop("incomplete boot areas");
 if(boots==2){check_disk(DISK "boot0",0,0);check_disk(DISK "boot1",0,0);}
 gadget(boots);
 for(int i=0;i<300 && !discover();i++)pause_ms(100);
 if(!udc[0])stop("UDC missing");
 put(CFG "/UDC",udc);
 logline("RAM-RESCUE UDC bound");
 const char *msg=boots?"RAM Rescue " KERNEL_RELEASE " | mmcblk0 " USER_BYTES_TEXT " bytes + boot0 + boot1 | RO | no shell\r\n":
                        "RAM Rescue " KERNEL_RELEASE " | mmcblk0 " USER_BYTES_TEXT " bytes | RO | no boot areas | no shell\r\n";
 long f=-1;
 for(;;){
  if(f<0)f=OPEN("/dev/ttyGS0",1|256|2048);
  if(f>=0){
   U i=0;
   for(int tries=0;tries<12 && i<len(msg);tries++){
    long n=WR(f,msg+i,len(msg)-i);
    if(n>0)i+=n;
    else if(n==-11)pause_ms(30);
    else{CLOSE(f);f=-1;break;}
   }
  }
  pause_ms(3000);
 }
}
#else
#include "rescue_fixture.h"
#endif
void _start(void){rescue();idle();}
