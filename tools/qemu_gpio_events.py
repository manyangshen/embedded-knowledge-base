#!/usr/bin/env python3
"""只读核对 qemu_gpio_probe.sh --events 的四次启动记录，不启动虚拟机。"""
import argparse
from pathlib import Path
import re
import sys

# BusyBox depmod in this specific two-module initramfs. Line order may vary.
EVDEV = {'evdev.ko:', 'alias input:b*v*p*e*-e*k*r*a*m*l*s*f*w* evdev'}
KEYS = {'gpio_keys.ko:', 'alias of:N*T*Cgpio-keys gpio_keys',
        'alias of:N*T*Cgpio-keysC* gpio_keys', 'alias platform:gpio-keys gpio_keys'}
UNBOUND = 'module=no driver=none deferred=no'
BOUND = 'module=yes driver=gpio-keys deferred=no'


def verify(log):
    """Keep observations in boot order. Never infer a release from a press."""
    if 'Kernel panic' in log:
        raise ValueError('客体内核 panic，请先查看首次异常')
    markers = ('RUN ', 'GUEST ', 'alias ', 'ALIAS ', 'modprobe:', 'STEP ', 'OBS ', 'READY ', 'EVENT ', 'END ')
    rows = iter(line for line in log.splitlines() if line.startswith(markers) or line.endswith('.ko:'))

    def expect(wanted):
        row = next(rows, None)
        if row != wanted:
            raise ValueError(f'{label} 预期 {wanted}，读到 {row or "记录结束"}')

    for label, code in [('cold-fallback', None), ('cold-missing', None), ('power', 116), ('volume', 115)]:
        missing = label == 'cold-missing'
        name, compat = ('gpio-keys', 'kb,wrong-key') if label == 'cold-fallback' else ('kb-keys', 'gpio-keys')
        expect(f'RUN {label}')
        expect(f'GUEST kernel=6.12.107+deb13-arm64 name={name} compatible={compat} pl061_status=absent')
        index = EVDEV if missing else EVDEV | KEYS
        if {next(rows, None) for _ in index} != index:
            raise ValueError(f'{label} 请核对 modules.dep 和 modules.alias 的条目')
        expect(f'OBS before {UNBOUND}')
        platform = f'of:N{name}T(null)C{compat}'
        expect(f'ALIAS platform={platform}')
        if code is None:
            expect(f'modprobe: module {platform} not found in modules.dep')
            expect('STEP platform rc=1')
            expect(f'OBS alias {UNBOUND}')
            if missing:
                expect('modprobe: module gpio_keys not found in modules.dep')
            expect(f'STEP by-name rc={int(missing)}')
            expect(f'OBS by-name {UNBOUND if missing else BOUND}')
        else:
            expect('STEP platform rc=0')
            expect(f'OBS alias {BOUND}')
            expect(f'OBS linux,code={code}')
            if not re.fullmatch(rf'ALIAS input[0-9]+=input:b\S+-e0,1,k{code:x},ramlsfw', next(rows, '')):
                raise ValueError(f'{label} 输入别名缺失或按键能力与 linux,code 不符')
            expect('OBS input evdev=no event=none node=none')
            node = re.fullmatch(r'OBS input evdev=yes event=(event[0-9]+) '
                                r'sys=([0-9]+:[0-9]+) node=\2', next(rows, ''))
            if not node:
                raise ValueError(f'{label} 缺少事件接口或字符节点与 sysfs 设备号不一致')
            expect(f'READY /dev/input/{node[1]}')
            for value in (1, 0):
                expect(f'EVENT 1 {code} {value}')
                expect('EVENT 0 0 0')
        expect('END gpio')
    if next(rows, None) is not None:
        raise ValueError('四组记录之后还有多余的观测')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('log', type=Path)
    args = parser.parse_args()
    try:
        verify(args.log.read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        sys.exit(f'记录核对失败：{exc}')
    print('四组记录核对通过。已区分别名不匹配和模块不在索引中，116 和 115 均有按下、松开和同步。', file=sys.stderr)
