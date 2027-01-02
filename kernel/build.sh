#!/bin/sh
# SPDX-License-Identifier: LicenseRef-MITNC-1.0
# Copyright (c) 2026 OpenStick Fusion contributors
# Run in a disposable native arm64 Linux workspace. No installation or devices.
set -eu
profile=fusion2
if [ "${1:-}" = --fusion3s ]; then
    profile=fusion3s
    shift
fi
console=no
if [ "${1:-}" = --pstore-console ]; then
    [ "$profile" = fusion3s ] || { echo 'Console requires --fusion3s' >&2; exit 2; }
    console=yes
    shift
fi
[ "$#" = 2 ] || { echo 'Usage: sh kernel/build.sh [--fusion3s [--pstore-console]] INPUTS NEW_DIRECTORY' >&2; exit 2; }
[ "$(uname -sm)" = "Linux aarch64" ] || exit 2
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
inputs=$(CDPATH='' cd -- "$1" && pwd)
mkdir -m 700 -- "$2"
work=$(CDPATH='' cd -- "$2" && pwd)
python3 -B "$here/prepare.py" "$inputs" "$work/delta"
mkdir "$work/linux" "$work/artifacts"
cd "$work/linux"
tar -xmJf "$inputs/linux-6.18.71.tar.xz" --strip-components=1
export LC_ALL=C TZ=UTC ARCH=arm64 KBUILD_BUILD_USER=lab KBUILD_BUILD_HOST=arm64
export KBUILD_BUILD_TIMESTAMP='2026-12-25 00:00:00 UTC' KBUILD_BUILD_VERSION=1
d=arch/arm64/boot/dts/qcom
cp "$here/fusion.dts" "$d/msm8916-thwc-ufi001c-fusion.dts"
echo 'dtb-$(CONFIG_ARCH_QCOM) += msm8916-thwc-ufi001c-fusion.dtb' >> "$d/Makefile"
for name in main.c smd.c txrx.c; do
    cp "$work/delta/$name" "drivers/net/wireless/ath/wcn36xx/$name"
done
if [ "$profile" = fusion3s ]; then
    if [ "$console" = yes ]; then
        export KBUILD_BUILD_TIMESTAMP='2027-01-02 00:00:00 UTC' KBUILD_BUILD_VERSION=2-console-lab
        sed 's/^# CONFIG_PSTORE_CONSOLE is not set$/CONFIG_PSTORE_CONSOLE=y/' "$here/fusion3s.config" > .config
    else
        cp "$here/fusion3s.config" .config
    fi
else
    cp "$here/fusion.config" .config
fi
make olddefconfig
if [ "$console" = yes ]; then
    grep -qx 'CONFIG_PSTORE_CONSOLE=y' .config
    grep -qx 'CONFIG_PSTORE_RAM=y' .config
    grep -qx 'CONFIG_PANIC_TIMEOUT=0' .config
fi
test "$(make -s kernelrelease)" = "6.18.71-ufi-$profile"
if [ "$profile" = fusion3s ]; then
    for f in CC_OPTIMIZE_FOR_SIZE USB_CONFIGFS_NCM VIRTIO_BLK VIRTIO_MMIO NET_SCH_FQ TCP_CONG_BBR QCOM_TSENS SECURITY_LANDLOCK SYN_COOKIES QCOM_SPMI_VADC; do
        grep -qx "CONFIG_$f=y" .config || { echo "missing $f" >&2; exit 1; }
    done
    for f in WIREGUARD NET_SCH_CAKE USB_DUMMY_HCD USB_NET_CDC_NCM WCN36XX QCOM_WCNSS_PIL TUN ZRAM; do
        grep -qx "CONFIG_$f=m" .config || { echo "missing module $f" >&2; exit 1; }
    done
    grep -qx 'CONFIG_DEFAULT_TCP_CONG="bbr"' .config
    grep -qx 'CONFIG_DEFAULT_NET_SCH="fq"' .config
fi
for f in IP_MULTIPLE_TABLES IPV6_MULTIPLE_TABLES FIB_RULES CFS_BANDWIDTH USB_CONFIGFS_MASS_STORAGE USB_F_MASS_STORAGE USB_CONFIGFS_ACM USB_F_ACM DEVTMPFS CGROUPS FHANDLE BLK_DEV_LOOP EXT4_FS OVERLAY_FS TMPFS_XATTR MMC_SDHCI_MSM USB_CHIPIDEA_MSM; do
    grep -qx "CONFIG_$f=y" .config || { echo "missing $f" >&2; exit 1; }
done
grep -qx 'CONFIG_CMDLINE=""' .config
make -j"${JOBS:-4}" Image qcom/msm8916-thwc-ufi001c-fusion.dtb modules
out="$work/artifacts"
cp arch/arm64/boot/Image "$out/Image"
cp "$d/msm8916-thwc-ufi001c-fusion.dtb" "$out/board.dtb"
cp drivers/net/tun.ko drivers/usb/gadget/udc/dummy_hcd.ko drivers/usb/class/cdc-acm.ko "$out/"
cp .config "$out/config"
cp modules.order modules.builtin modules.builtin.modinfo "$out/"
sed 's/\.o$/.ko/' modules.order > "$work/ko-list"
tar -czf "$out/modules.tar.gz" -T "$work/ko-list"
echo "Built $out"
