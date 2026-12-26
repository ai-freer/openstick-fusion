// SPDX-License-Identifier: LicenseRef-MITNC-1.0
// Copyright (c) 2026 OpenStick Fusion contributors
typedef unsigned long u64;
static long sc(long no,long a,long b,long c,long d){
 register long nr asm("x8")=no, x asm("x0")=a,y asm("x1")=b,z asm("x2")=c,w asm("x3")=d;
 asm volatile("svc 0":"+r"(x):"r"(nr),"r"(y),"r"(z),"r"(w):"memory","cc");return x;
}
void _start(void) {
 char msg[256];long len=sc(63,0,(long)msg,sizeof(msg),0);
 long f=sc(56,-100,(long)"/dev/ttyGS0",1|256|2048,0);
 if(f>=0 && len>0)sc(64,f,(long)msg,len,0);
 sc(93,0,0,0,0);
}
