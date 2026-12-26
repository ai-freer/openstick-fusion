// SPDX-License-Identifier: LicenseRef-MITNC-1.0
// Copyright (c) 2026 OpenStick Fusion contributors
// AArch64 Linux restart2. Fixed argument only, no shell or device writes.
void _start(void){
    register long x8 asm("x8")=142, x0 asm("x0")=0xfee1deadUL,
        x1 asm("x1")=672274793UL, x2 asm("x2")=0xA1B2C3D4UL,
        x3 asm("x3")=(long)"bootloader";
    asm volatile("svc 0":"+r"(x0):"r"(x8),"r"(x1),"r"(x2),"r"(x3):"memory","cc");
    x8=93;x0=1;
    asm volatile("svc 0":"+r"(x0):"r"(x8):"memory","cc");
    for(;;){}
}
