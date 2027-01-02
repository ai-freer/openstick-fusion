// SPDX-License-Identifier: LicenseRef-MITNC-1.0
// Copyright (c) 2026 OpenStick Fusion contributors
// Updated 2027-01-03. Best-effort telemetry only, never a storage barrier.
// Linux AArch64 syscall numbers and structures. No libc or shared state.
// Native13 ARM64 only. Dedicated, best-effort USB diagnostic messages.
// Build twice: standard exitrd tx and a last-close helper for ufi-status.
// Never address storage. File descriptor 3 belongs to the caller in CLOSE_ONLY.
typedef unsigned long word;
enum { OPENAT=56, CLOSE=57, READ=63, WRITE=64, EXIT=93,
       SETITIMER=103, RT_SIGACTION=134, RT_SIGPROCMASK=135, ALRM=14 };
static long sc(long no,long a,long b,long c,long d){
 register long nr asm("x8")=no, x asm("x0")=a,y asm("x1")=b,z asm("x2")=c,w asm("x3")=d;
 asm volatile("svc 0":"+r"(x):"r"(nr),"r"(y),"r"(z),"r"(w):"memory","cc");return x;
}
static void interrupt(int sig) { (void)sig; }
static int deadline(void) {
 // Linux AArch64 kernel ABI, no libc. No SA_RESTART. Keep this process
 // alive through explicit close: exit teardown cancels timers too soon.
 struct { void (*handle)(int); word flags, restorer, mask; } a={interrupt,0,0,0};
 word unmask=1UL<<(ALRM-1);
 struct {long sec,usec;} t[2]={{0,200000},{0,200000}};
 if (sc(RT_SIGACTION,ALRM,(long)&a,0,8)<0) return -1;
 if (sc(RT_SIGPROCMASK,1,(long)&unmask,0,8)<0) return -1;
 return sc(SETITIMER,0,(long)t,0,0)<0 ? -1 : 0;
}
void _start(void) {
#ifdef CLOSE_ONLY
 long fd=3;
#else
 char msg[256]; long len=sc(READ,0,(long)msg,sizeof(msg),0);
 if (len<=0) {sc(EXIT,0,0,0,0);__builtin_unreachable();}
 long fd=sc(OPENAT,-100,(long)"/dev/ttyGS0",1|256|2048,0);
#endif
 int failed=0;
 if(fd>=0){
  failed=deadline()<0;
#ifndef CLOSE_ONLY
  // Queue immediately. Do not wait for the host to start reading.
  sc(WRITE,fd,(long)msg,len,0);
#endif
  // Never retry close after interruption. gs_close discards undelivered
  // output when its interruptible drain wait is over.
  sc(CLOSE,fd,0,0,0);
 }
 sc(EXIT,failed,0,0,0);
 __builtin_unreachable();
}
