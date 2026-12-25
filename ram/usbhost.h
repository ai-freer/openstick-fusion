// SPDX-License-Identifier: LicenseRef-MITNC-1.0
// Copyright (c) 2026 OpenStick Fusion contributors
// Included only from rescue_fixture.h. All media are tmpfs sparse files.
static void load_usb_test_module(const char *path){
 long fd=OPEN(path,0);
 if(fd<0||S(273,fd,"",0,0,0)<0)stop(path);
 CLOSE(fd);
}
static void mark(long fd,int index,U bytes){
 static B a[512],b[512];
 a[0]='A'+index;b[0]='Z'-index;
 if(S(68,fd,a,512,0,0)!=512 || S(68,fd,b,512,bytes-512,0)!=512)
  stop("fixture marker failure");
}
static void host_disk(const char *dev,const char *ro,int index,U bytes){
 for(int i=0;i<120 && !exists(dev);i++)pause_ms(100);
 if(!exists(dev))stop(dev);
 expect(ro,"1");
 check_disk(dev,bytes,0);
 long fd=OPEN(dev,0);
 B a[512],b[512];
 if(fd<0||S(67,fd,a,512,0,0)!=512||S(67,fd,b,512,bytes-512,0)!=512)
  stop("fixture read failure");
 if(a[0]!='A'+index || b[0]!='Z'-index)stop("fixture marker mismatch");
 CLOSE(fd);
 // For this test-only QEMU virtual SCSI host, sd_open should return -EROFS.
 // The descriptor is never written to, even if a driver erroneously grants it.
 long rw=OPEN(dev,2);
 if(rw>=0){CLOSE(rw);stop("fixture O_RDWR unexpectedly accepted");}
 if(rw!=-30)stop("fixture O_RDWR did not return EROFS");
 logline("FIXTURE synthetic O_RDWR refused EROFS");
 logline(index==0?"FIXTURE USB host USER first+last RO":
         (index==1?"FIXTURE USB host BOOT0 first+last RO":"FIXTURE USB host BOOT1 first+last RO"));
}
static void test_usb(int boots){
 load_usb_test_module("/cdc-acm.ko");
 load_usb_test_module("/dummy_hcd.ko");
 for(int i=0;i<50 && !discover();i++)pause_ms(100);
 if(!eq(udc,"dummy_udc.0"))stop("fixture requires dummy UDC");
 put(CFG "/UDC",udc);
 logline("FIXTURE bound mock USB");
 host_disk("/dev/sda","/sys/class/block/sda/ro",0,SIZE);
 if(boots){
  host_disk("/dev/sdb","/sys/class/block/sdb/ro",1,4194304);
  host_disk("/dev/sdc","/sys/class/block/sdc/ro",2,4194304);
 }else if(exists("/dev/sdb"))stop("unexpected extra LUN");
 if(!exists("/dev/ttyACM0"))stop("missing host ACM");
 logline("FIXTURE pass: USB host RO and ACM");
}
