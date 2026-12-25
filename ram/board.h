// SPDX-License-Identifier: LicenseRef-MITNC-1.0
// Copyright (c) 2026 OpenStick Fusion contributors
// One tested UFI001C-compatible 2 GiB / 32 GB layout. LBAs are inclusive.
// Board selection is a build-time constraint. Never relax checks to fit a new disk.
#define USER_SECTORS 61071360UL
#define USER_BYTES (USER_SECTORS * 512UL)
#define USER_BYTES_TEXT "31268536320"
#define ABOOT_RANGE 11,524288,526335
#define BOOT_RANGE 12,526336,657407
#define OLD_ROOT_RANGE 14,659456,7405534
#define DATA_RANGE 15,7405568,61069311
