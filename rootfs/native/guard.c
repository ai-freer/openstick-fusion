// SPDX-License-Identifier: LicenseRef-MITNC-1.0
// Copyright (c) 2026 OpenStick Fusion contributors
// UFI001C boot guard. No write access to block devices or mass-storage function.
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
#define SECTORS 61071360UL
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
    field("layout_p11_p12_p14_p15=",part(11,524288,526335)&&part(12,526336,657407)&&
          part(14,659456,7405534)&&part(15,7405568,61069311)?"OK":"MISMATCH");
}
static int acm(void){
    if(MOUNT("configfs","/sys/kernel/config",14)<0 || MK(G)<0)return 0;
    if(!put(G "/idVendor","0x1d6b")||!put(G "/idProduct","0x0104")||
       !put(G "/bDeviceClass","0xef")||!put(G "/bDeviceSubClass","2")||
       !put(G "/bDeviceProtocol","1")||MK(G "/strings/0x409")<0||
       !put(G "/strings/0x409/manufacturer","OpenStick Lab")||
       !put(G "/strings/0x409/product","Fusion Native13 Status")||
       !put(G "/strings/0x409/serialnumber","FUSIONNATIVE13")||MK(C)<0||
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
// Only an initial ENOENT on open may be transient. Never change protection.
#define BOOT0_RO SYS "boot0/ro"
#define BOOT1_RO SYS "boot1/ro"
#define RO_RETRIES 100
#define RO_PAUSE_MS 20
enum ro_state { RO_OK, RO_WAIT, RO_WRITABLE, RO_EMPTY, RO_INVALID,
                RO_GONE, RO_OPEN_ERROR, RO_READ_ERROR, RO_CLOSE_ERROR };
struct sample { enum ro_state state; long err; };
static struct sample sample_ro(const char *path,int seen){
    char b[8];
    long fd=OPEN(path,0);
    if(fd==-2)return (struct sample){seen?RO_GONE:RO_WAIT,0};
    if(fd<0)return (struct sample){RO_OPEN_ERROR,-fd};
    long n=READ(fd,b,sizeof b);
    long rc=CLOSE(fd);
    if(n<0)return (struct sample){RO_READ_ERROR,-n};
    if(rc<0)return (struct sample){RO_CLOSE_ERROR,-rc};
    if(n==0)return (struct sample){RO_EMPTY,0};
    if(n==2 && b[1]=='\n'){
        if(b[0]=='1')return (struct sample){RO_OK,0};
        if(b[0]=='0')return (struct sample){RO_WRITABLE,0};
    }
    return (struct sample){RO_INVALID,0};
}
static void describe(struct sample s,int timeout){
    switch(s.state){
    case RO_OK:add("RO");break;
    case RO_WAIT:add(timeout?"MISSING_TIMEOUT":"MISSING");break;
    case RO_GONE:add("DISAPPEARED");break;
    case RO_WRITABLE:add("WRITABLE");break;
    case RO_EMPTY:add("EMPTY");break;
    case RO_INVALID:add("INVALID");break;
    case RO_OPEN_ERROR:add("OPEN_ERRNO_");num(s.err);break;
    case RO_READ_ERROR:add("READ_ERRNO_");num(s.err);break;
    case RO_CLOSE_ERROR:add("CLOSE_ERRNO_");num(s.err);break;
    }
}
static int boot_readonly(void){
    int seen0=0,seen1=0;
    for(unsigned i=0;;i++){
        struct sample a=sample_ro(BOOT0_RO,seen0),b=sample_ro(BOOT1_RO,seen1);
        int ready=a.state==RO_OK && b.state==RO_OK;
        if(!ready && a.state<=RO_WAIT && b.state<=RO_WAIT && i<RO_RETRIES){
            seen0=a.state==RO_OK;seen1=b.state==RO_OK;
            sleepms(RO_PAUSE_MS);
            continue;
        }
        cursor=0;
        add("ROCHECK try=");num(i+1);
        add(" boot0=");describe(a,i==RO_RETRIES);
        add(" boot1=");describe(b,i==RO_RETRIES);
        add("\n");WRITE(1,report,cursor);
        return ready;
    }
}
static int run(void){
 if(!is("/proc/sys/kernel/osrelease",KERNEL_RELEASE)||
 !is(DT "/compatible","thwc,ufi001c")||
 !is(DT "/soc@0/remoteproc@4080000/status","disabled")||
 !is(DT "/soc@0/remoteproc@a204000/status","okay"))return 1;
 if(!acm())return 2;
 for(int i=0;i<100;i++){if(bind_one())break;if(i==99)return 3;sleepms(100);}
 for(int i=0;i<180&&!is(SYS "/device/type","MMC");i++)sleepms(100);
 if(!is(SYS "/device/type","MMC"))return 4;
 long fd=OPEN(MMC,0);if(fd<0)return 5;
 u64 bytes=0; int sector=0;
 if(IOCTL(fd,0x80081272,&bytes)<0||bytes!=NBYTES||IOCTL(fd,0x1268,&sector)<0||sector!=512)return 6;
 check_tables(fd);
 CLOSE(fd);
 if(!same(report,"GPT_primary=OK\r\nGPT_backup=OK\r\nGPT_pair=OK\r\nlayout_p11_p12_p14_p15=OK\r\n"))return 7;
 if(!boot_readonly())return 8;
 for(int i=15*128;i<2048;i++)if(tbl[0][i])return 9;
 for(int j=1;j<=14;j++){
   byte *entry=tbl[0]+(j-1)*128;
   if(le64(entry+32)<34)return 11;
   for (int i=1;i<j;i++){
     byte *prior=tbl[0]+128*(i-1);
     if(le64(prior+40)>=le64(entry+32)&&le64(entry+40)>=le64(prior+32))return 12;
   }
   if(!(le64(entry)||le64(entry+8)) || le64(entry+32)>le64(entry+40) || le64(entry+40)>=7405568)return 10;
 }
 return 0;
}
void _start(void){int rc=run();SC(93,rc,0,0,0,0);for(;;){}}
