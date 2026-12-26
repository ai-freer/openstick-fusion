# SPDX-License-Identifier: LicenseRef-MITNC-1.0
# Copyright (c) 2026 OpenStick Fusion contributors
"""Offline VM selection and accounting checks. No image, compiler or QEMU needed."""
import argparse
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch
import vm
import build
import read_status

if not __debug__:
    raise RuntimeError('enable Python assertions')


def args(only=None,usb=None,control=False,version=build.RELEASE):
    return argparse.Namespace(folder=Path('unused'),only=only,usb=usb,control=control,version=version)


# Invalid selections must fail before opening images or starting a partial run.
for options,error in [
    (['--only','USB_ONE'],'require --usb'),
    (['--only','GOOD','USB_THREE'],'require --usb'),
    (['--only','USB_DIAG','--only','GOOD'],'require --usb'),
    (['--control','--only','USB_ONE'],'cannot use --control'),
    (['--control','--usb','unused'],'cannot be combined'),
    (['--fusion3s','--control'],'--fusion3s'),
    (['--fusion3s','--only','USB_ONE'],'require --usb'),
]:
    cmd=[sys.executable,'-B',Path(vm.__file__),'unused',*options]
    result=subprocess.run(cmd,capture_output=True,text=True)
    assert result.returncode!=0 and not result.stdout and error in result.stderr,options
    print('PASS rejected',' '.join(options))

with patch.object(Path,'is_file',return_value=False):
    for request,reason in [(args([]),'no VM cases'),(args(usb=Path('unused')),'missing --usb module')]:
        try:
            vm.plan_cases(request)
        except ValueError as error:
            assert reason in str(error)
        else:
            raise AssertionError(reason)

with patch.object(Path,'is_file',return_value=True):
    for request,counts in [(args(),[6,9]),(args(control=True),[6,9]),
                           (args(usb=Path('unused')),[8,10]),(args(['GOOD']),[0,1])]:
        plan=vm.plan_cases(request)
        assert [len(plan[role]) for role in vm.ROLES]==counts
    mixed=vm.plan_cases(args(['USB_ONE','GOOD'],Path('unused')))
    assert mixed=={'rescue':['USB_ONE'],'diagnostics':['GOOD']}
print('PASS VM plans and module preflight')

# The standalone serial reader and the image tools must select the same kernels.
assert build.RELEASE==read_status.RELEASE
assert build.FUSION3S==read_status.FUSION3S=='6.18.71-ufi-fusion3s'
for role in vm.ROLES:
    assert vm.filename(role)==f'fusion-{build.RELEASE}-{role}.img'
    assert vm.filename(role,build.FUSION3S)==f'fusion-{build.FUSION3S}-{role}.img'
for version in (build.CONTROL,'6.18.71-ufi-fusion3'):
    try:
        vm.filename('rescue',version)
    except ValueError:
        continue
    raise AssertionError('accepted unsupported release')
for selected,actual in [(build.RELEASE,build.FUSION3S),(build.FUSION3S,build.RELEASE)]:
    with (patch.object(vm,'check_sha') as checksum,
          patch.object(Path,'read_bytes',return_value=b''),
          patch.object(vm,'split',return_value=(f'Linux version {actual} '.encode(),b'',b'','')),
          patch.object(vm,'launch') as launch,redirect_stdout(StringIO())):
        try:
            vm.run(args(['DELIVERY'],version=selected))
        except AssertionError:
            pass
        else:
            raise AssertionError('accepted mismatched image')
        checksum.assert_called_once_with(Path('unused'),selected)
        launch.assert_not_called()
print('PASS RAM profile selection and cross-version rejection')

# DELIVERY selects two distinct tests. Keep the historical PASS line format.
out=StringIO()
with (patch.object(vm,'control_image',return_value=b''),
      patch.object(vm,'split',return_value=(b'',b'',b'','')),
      patch.object(vm,'release',return_value=vm.CONTROL),
      patch.object(vm,'launch') as launch,
      patch.object(vm,'check_diagnostics'),patch.object(vm,'check_rescue'),
      redirect_stdout(out)):
    vm.run(args(['DELIVERY'],control=True))
assert launch.call_count==2
lines=out.getvalue().splitlines()
assert lines[0]=='PLAN 2 rescue=1 diagnostics=1'
assert [s for s in lines if s.startswith('PASS ')]==[
    f'PASS {vm.CONTROL} {role} DELIVERY 256' for role in vm.ROLES]
assert lines[-1]=='SUMMARY passed=2/2 rescue=1/1 diagnostics=1/1'

out=StringIO()
with patch.object(vm,'run_cases'),redirect_stdout(out):
    try:
        vm.run(args(['GOOD']))
    except RuntimeError as error:
        assert 'incomplete' in str(error)
    else:
        raise AssertionError('silent skip')
assert 'SUMMARY passed=0/1 rescue=0/0 diagnostics=0/1' in out.getvalue()
print('PASS role counts and incomplete run rejection')
