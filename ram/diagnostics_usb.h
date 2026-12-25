// SPDX-License-Identifier: LicenseRef-MITNC-1.0
// Copyright (c) 2026 OpenStick Fusion contributors
// VM-only USB loopback test. Included only when USB_DIAG is set.
static void usb_error(const char *reason){
    emit(reason);
    for(;;)sleepms(1000);
}
static void mock_driver(const char *path){
    long fd=OPEN(path,0);
    if(fd<0||SC(273,fd,"",0,0,0)<0)usb_error(path);
    CLOSE(fd);
}
static long mock_host_fd;
static void mock_connect(void){
    mock_driver("/cdc-acm.ko");
    mock_driver("/dummy_hcd.ko");
    char state[64];
    if(readpath("/sys/class/udc/dummy_udc.0/state",state,sizeof(state))<0||!bind_one())
        usb_error("FIXTURE single dummy UDC required");
    long f=-1;
    for(int i=0;i<100&&f<0;i++){
        sleepms(50);
        f=OPEN("/dev/ttyACM0",256|2048);
    }
    if(f<0)usb_error("FIXTURE no ACM port");
    mock_host_fd=f;
    for(int i=0;i<2;i++){
        long fd=i?OPEN("/dev/ttyGS0",256|2048):f;
        u32 t[20];
        if(fd<0 || IOCTL(fd,0x5401,t)<0)usb_error("FIXTURE serial read settings");
        t[0]=t[1]=t[3]=0; // no translation, canonical input or echo
        if(IOCTL(fd,0x5402,t)<0)usb_error("FIXTURE serial raw");
        if(i)CLOSE(fd);
    }
}
static void mock_read(void){
    byte received[1800];
    u64 n=0;
    for(int i=0;i<100&&n<cursor;i++){
        sleepms(30);
        long r=READ(mock_host_fd,received+n,cursor-n);
        if(r>0)n+=r;
    }
    if(n!=cursor || !match(received,(const byte*)report,cursor))
        usb_error("FIXTURE ACM data mismatch");
    if(OPEN("/dev/sda",0)>=0)usb_error("FIXTURE unexpected disk");
    emit("FIXTURE host ACM matches report and no disk");
}
