#!/usr/bin/env python3
"""在当前 Linux 视图只读比较 sysfs 与指定 /dev 节点。不会打开设备。"""
import argparse
import os
from pathlib import Path
import re
import stat
import sys


def component(value):
    if not value or value in {'.', '..'} or '/' in value:
        raise argparse.ArgumentTypeError('设备类和设备名须为单个路径分量')
    return value


def compare(expected, node_stat, block):
    right_kind = stat.S_ISBLK if block else stat.S_ISCHR
    if not right_kind(node_stat.st_mode):
        return '节点类型不符。请核对字符设备、块设备和路径。'
    actual = f'{os.major(node_stat.st_rdev)}:{os.minor(node_stat.st_rdev)}'
    if actual != expected:
        return f'节点设备号 {actual} 与 sysfs 不符。先核对设备名和链接目标。'
    return f'节点设备号 {actual} 与 sysfs 一致。仍需另查权限和实际功能。'


def inspect(attribute, node, block):
    try:
        expected = attribute.read_text(encoding='ascii').strip()
    except FileNotFoundError:
        print('当前视图缺少 sysfs 的 dev 属性。请确认类名、设备名及该接口是否分配设备号。')
        return
    if not re.fullmatch(r'[0-9]+:[0-9]+', expected):
        raise ValueError('sysfs 的 dev 属性不是十进制 主设备号:次设备号')
    print(f'{attribute} = {expected}')
    try:
        node_stat = node.stat()
    except FileNotFoundError:
        print(f'{node} 在当前视图中不存在或链接目标缺失。先核对设备路径、挂载和节点创建规则。')
        return
    print(f'{node} {compare(expected, node_stat, block)}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('device_class', type=component, help='例如 tty、mem 或 block')
    parser.add_argument('device', type=component, help='sysfs 类下的设备名')
    parser.add_argument('node', type=Path, help='期望的 /dev 节点绝对路径')
    args = parser.parse_args()
    if Path('/dev') not in args.node.parents or '..' in args.node.parts:
        parser.error('请显式指定 /dev 下的节点')
    attribute = Path('/sys/class') / args.device_class / args.device / 'dev'
    try:
        inspect(attribute, args.node, args.device_class == 'block')
    except (OSError, ValueError) as exc:
        print(f'无法完成检查：{exc}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
