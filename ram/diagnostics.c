// SPDX-License-Identifier: LicenseRef-MITNC-1.0
// Copyright (c) 2026 OpenStick Fusion contributors
// Diagnostic-only ARM64 Linux PID 1. No libc, shell, networking or disk export.
typedef unsigned long u64;
typedef unsigned int u32;
typedef unsigned char byte;
static long syscall5(long no,long a,long b,long c,long d,long e) {
    register long nr asm("x8")=no, x asm("x0")=a, y asm("x1")=b,
                  z asm("x2")=c, w asm("x3")=d, v asm("x4")=e;
    asm volatile("svc 0":"+r"(x):"r"(nr),"r"(y),"r"(z),"r"(w),"r"(v):"memory","cc");
    return x;
}
#define SC(no,a,b,c,d,e) syscall5(no,(long)(a),(long)(b),(long)(c),(long)(d),(long)(e))
#define OPEN(path,flags) SC(56,-100,path,flags,0,0)
#define CLOSE(fd) SC(57,fd,0,0,0,0)
#define READ(fd,p,n) SC(63,fd,p,n,0,0)
#define WRITE(fd,p,n) SC(64,fd,p,n,0,0)
#define IOCTL(fd,op,p) SC(29,fd,op,p,0,0)
#define MK(dir) SC(34,-100,dir,0755,0,0)
#define MOUNT(type,path,flags) SC(40,type,path,type,flags,0)
#define G "/sys/kernel/config/usb_gadget/helio"
#define C G "/configs/c.1"
#define A G "/functions/acm.report"
#include "board.h"
#define SECTORS USER_SECTORS
#define NBYTES (512UL*SECTORS)
#define MMC "/dev/mmcblk0"
#define SYS "/sys/class/block/mmcblk0"
#define DT "/sys/firmware/devicetree/base"
static u64 length(const char *s){u64 i=0;while(s[i])i++;return i;}
static int same(const char *a,const char *b){while(*a && *a==*b){a++;b++;}return *a==*b;}
static void sleepms(long ms){long t[2]={ms/1000,ms%1000*1000000};SC(101,t,0,0,0,0);}
static void emit(const char *s){
    long f=OPEN("/dev/kmsg",1|2048);
    if(f>=0){WRITE(f,s,length(s));CLOSE(f);}
}
static long readpath(const char *path,char *buf,long cap){
    long f=OPEN(path,0);if(f<0)return -1;
    long n=READ(f,buf,cap-1);CLOSE(f);
    if(n<0)return -1;
    buf[n]=0;return n;
}
static int is(const char *path,const char *value){
    char buf[160];long n=readpath(path,buf,sizeof(buf));
    if(n<=0)return 0;
    if(buf[n-1]=='\n')buf[n-1]=0;
    return same(buf,value);
}
static int put(const char *p,const char *s){
    long f=OPEN(p,1);if(f<0)return 0;
    long n=WRITE(f,s,length(s));CLOSE(f);return n==(long)length(s);
}
static char report[1800];
static u64 cursor;
static void add(const char *s){
    while(*s && cursor+1<sizeof(report))report[cursor++]=*s++;
    report[cursor]=0;
}
static void num(u64 v){
    char tmp[24];int i=23;tmp[i]=0;
    do{tmp[--i]='0'+v%10;v/=10;}while(v);add(tmp+i);
}
static void field(const char *label,const char *s){add(label);add(s);add("\r\n");}
static u32 le32(const byte *p){return (u32)p[0]|(u32)p[1]<<8|(u32)p[2]<<16|(u32)p[3]<<24;}
static u64 le64(const byte *p){return (u64)le32(p)|((u64)le32(p+4)<<32);}
static u32 crc(const byte *p,u32 n){
    u32 x=~0U;
    while(n--){x^=*p++;for(int j=0;j<8;j++)x=(x>>1)^((0U-(x&1))&0xedb88320U);}
    return ~x;
}
static int fetch(long fd,byte *p,u64 n,u64 lba){
    return SC(67,fd,p,n,lba*512,0)==(long)n;
}
static byte h[2][512],tbl[2][2048];
static int gpt(long fd,int i){
    const u64 here=i?SECTORS-1:1, other=i?1:SECTORS-1;
    byte *a=h[i];
    if(!fetch(fd,a,512,here))return 0;
    if(le64(a)!=0x5452415020494645UL || le32(a+8)!=65536 || le32(a+12)!=92)return 0;
    if(le64(a+24)!=here || le64(a+32)!=other || le64(a+40)!=34 ||
       le64(a+48)!=SECTORS-34 || le32(a+80)!=16 || le32(a+84)!=128)return 0;
    u32 sum=le32(a+16);for(int j=16;j<20;j++)a[j]=0;
    if(crc(a,92)!=sum)return 0;
    u64 b=le64(a+72);
    if(i ? (b<SECTORS-33 || b>SECTORS-5) : b!=2)return 0;
    return fetch(fd,tbl[i],2048,b) && crc(tbl[i],2048)==le32(a+88);
}
static int match(const byte *a,const byte *b,int n){while(n--)if(*a++!=*b++)return 0;return 1;}
static int part(int index,u64 start,u64 end){
    byte *p=tbl[0]+128*(index-1);
    return (le64(p)||le64(p+8)) && le64(p+32)==start && le64(p+40)==end;
}
static void check_tables(long f){
    int a=gpt(f,0),b=gpt(f,1);
    field("GPT_primary=",a?"OK":"FAIL");
    field("GPT_backup=",b?"OK":"FAIL");
    if(!a||!b||!match(h[0]+56,h[1]+56,16)||!match(tbl[0],tbl[1],2048)){
        field("GPT_pair=","FAIL");return;
    }
    field("GPT_pair=","OK");
    field("layout_p11_p12_p14_p15=",part(ABOOT_RANGE)&&part(BOOT_RANGE)&&
          part(OLD_ROOT_RANGE)&&part(DATA_RANGE)?"OK":"MISMATCH");
}
static void storage(long f,int physical){
    u64 bytes=0;int block=0,one=1,ro=0;
    if(IOCTL(f,0x80081272,&bytes)<0 || IOCTL(f,0x1268,&block)<0){
        field("storage=","GEOMETRY_FAILED");return;
    }
    add("bytes=");num(bytes);add(" sector=");num(block);add("\r\n");
    if(bytes!=NBYTES || block!=512){field("storage=","SIZE_MISMATCH");return;}
    // Linux runtime read-only controls only. Never program permanent protection.
    if(IOCTL(f,0x125d,&one)<0 ||
       (physical && (!put(SYS "/force_ro","1")||!is(SYS "/ro","1"))) ||
       IOCTL(f,0x125e,&ro)<0 || ro!=1){field("storage=","RO_FAILED");return;}
    field("storage=","READ_ONLY");
    check_tables(f);
}
static void ram(void){
    char buf[256];long n=readpath("/proc/meminfo",buf,sizeof(buf));
    if(n>9){
        char *s=buf;while(*s && (*s<'0'||*s>'9'))s++;
        u64 kib=0;while(*s>='0' && *s<='9')kib=kib*10+(*s++-'0');
        add("MemTotal_KiB=");num(kib);add("\r\n");
    }
    n=readpath(DT "/memory@80000000/reg",buf,sizeof(buf));
    if(n<0)n=readpath(DT "/memory@40000000/reg",buf,sizeof(buf)); // QEMU virt
    // msm8916 uses two address cells and two size cells. LK may split banks.
    if(n<=0 || n%16 || n>=255){field("DT_memory=","UNKNOWN");return;}
    u64 bytes=0;
    for(long j=0;j<n;j+=16){
        u64 span=0;for(int i=8;i<16;i++)span=(span<<8)|(byte)buf[j+i];
        bytes+=span;
    }
    add("DT_memory_MiB=");num(bytes>>20);add("\r\n");
}
static void tun(void){
    long f=OPEN("/tun.ko",0);
    if(f<0){field("TUN=","NO_MODULE");return;}
    long ret=SC(273,f,"",0,0,0);CLOSE(f);
    if(ret<0 && ret!=-17){field("TUN=","LOAD_FAILED");return;}
    f=OPEN("/dev/net/tun",0);u32 features=0;
    int ok=f>=0 && IOCTL(f,0x800454cf,&features)==0 && (features&1);
    if(f>=0)CLOSE(f);
    field("TUN=",ok?"GETFEATURES_OK":"CHECK_FAILED");
}
static int acm(void){
    if(MOUNT("configfs","/sys/kernel/config",14)<0 || MK(G)<0)return 0;
    if(!put(G "/idVendor","0x1d6b")||!put(G "/idProduct","0x0104")||
       !put(G "/bDeviceClass","0xef")||!put(G "/bDeviceSubClass","2")||
       !put(G "/bDeviceProtocol","1")||MK(G "/strings/0x409")<0||
       !put(G "/strings/0x409/manufacturer","OpenStick Lab")||
       !put(G "/strings/0x409/product","Fusion 618 RAM Diagnostics")||
       !put(G "/strings/0x409/serialnumber","FUSIONDIAG618")||MK(C)<0||
       !put(C "/MaxPower","500")||MK(A)<0||
       SC(36,A,-100,C "/acm.report",0,0)<0)return 0;
    return is(A "/port_num","0");
}
struct dirent64 { u64 ino,off;unsigned short rec;byte type;char name[]; };
static int bind_one(void){
    byte b[2048] __attribute__((aligned(8)));char name[120];
    long f=OPEN("/sys/class/udc",0);if(f<0)return 0;
    long n;int count=0;
    while((n=SC(61,f,b,sizeof(b),0,0))>0){
        for(long i=0;i<n;){
            struct dirent64 *d=(void*)(b+i);
            if(d->rec<20||i+d->rec>n){CLOSE(f);return 0;}
            if(d->name[0]!='.'){
                u64 l=length(d->name);if(!l || l>=sizeof(name)||++count!=1){CLOSE(f);return 0;}
                for(u64 j=0;j<=l;j++)name[j]=d->name[j];
            }
            i+=d->rec;
        }
    }
    CLOSE(f);return n==0 && count==1 && put(G "/UDC",name);
}
#ifdef TEST_DISK
#include "diagnostics_fixture.h"
#endif
static int inspect(int board){
#ifdef TEST_DISK
    (void)board;fixture();return 1;
#else
    if(!board){field("storage=","SKIP_NOT_UFI");return 1;}
    if(!is(SYS "/device/type","MMC"))return 0;
    long fd=OPEN(MMC,0);if(fd<0)return 0;
    storage(fd,1);CLOSE(fd);
    field("boot0_ro=",is(SYS "boot0/ro","1")?"YES":"UNKNOWN");
    field("boot1_ro=",is(SYS "boot1/ro","1")?"YES":"UNKNOWN");
    return 1;
#endif
}
static void deliver(void){
    // Status only. No commands accepted, no login. Re-open for late Mac readers.
    static long fd=-1;
    if(fd<0)fd=OPEN("/dev/ttyGS0",1|256|2048);
    if(fd<0)return;
    u64 i=0;
    for(int tries=0;tries<12 && i<cursor;tries++){
        long n=WRITE(fd,report+i,cursor-i);
        if(n>0)i+=n;else if(n==-11)sleepms(30);else {CLOSE(fd);fd=-1;break;}
    }
}
#ifdef USB_DIAG
#include "diagnostics_usb.h"
#endif
void _start(void){
    if(MOUNT("devtmpfs","/dev",2)<0 || MOUNT("sysfs","/sys",14)<0 || MOUNT("proc","/proc",14)<0){
        emit("HELIO mount error");for(;;)sleepms(5000);
    }
    emit("HELIO RAM INIT START");
    add("BEGIN HELIO\r\n");
    field("kernel=",is("/proc/sys/kernel/osrelease",KERNEL_RELEASE)?KERNEL_RELEASE:"UNEXPECTED");
    int board=is(DT "/compatible","thwc,ufi001c");
    field("board=",board?"thwc,ufi001c":"OTHER");
    ram();
    field("MPSS=",is(DT "/soc@0/remoteproc@4080000/status","disabled")?"DISABLED":"UNKNOWN");
    field("WCNSS_DT=",is(DT "/soc@0/remoteproc@a204000/status","okay")?"ENABLED":"UNKNOWN");
    field("WiFi=","NOT_STARTED");
    tun();
    int prepared=acm(),bound=0,done=0;
    field("ACM_config=",prepared?"OK":"FAIL");
    add("disk_export=OFF shell=OFF\r\n");
#ifdef USB_DIAG
    if(!prepared)usb_error("FIXTURE ACM config failed");
    mock_connect();bound=1;
#endif
    u64 mark=cursor;
    for(u64 tick=0;;tick++){
        if(prepared && !bound)bound=bind_one();
        if(!done){
            cursor=mark;report[cursor]=0;done=inspect(board);
            if(!done)field("storage=",tick>=90?"NO_MMC":"WAIT_MMC");
        }
        if(tick%10==0){
            u64 save=cursor;
            field("UDC=",bound?"BOUND":"NOT_BOUND");
            add("END HELIO\r\n");
            if(!tick||tick==100){emit("HELIO RAM STATUS");emit(report);}
            if(bound)deliver();
#ifdef USB_DIAG
            mock_read();
            for(;;)sleepms(1000);
#endif
            cursor=save;report[save]=0;
        }
        sleepms(200);
    }
}
