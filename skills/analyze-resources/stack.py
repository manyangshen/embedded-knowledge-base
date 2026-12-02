#!/usr/bin/env python3
"""读取 GCC .su 中的单函数静态栈帧及动态限定信息。"""
import argparse
import re
import sys


def main():
    p = argparse.ArgumentParser(description='排序 GCC .su 单函数栈帧，非调用链栈上界')
    p.add_argument('files', nargs='+')
    p.add_argument('--limit', required=True, type=int, help='单函数告警阈值，单位字节')
    a = p.parse_args()
    if a.limit < 0:
        p.error('阈值不能为负数')
    rows = []
    for path in a.files:
        with open(path, encoding='utf-8') as f:
            for line_no, line in enumerate(f, 1):
                parts = line.rstrip('\n\r').split('\t')
                if len(parts) != 3 or not re.search(r':\d+:\d+:.+', parts[0]) or not parts[1].isdigit() or not parts[2].strip():
                    raise ValueError(f'{path}:{line_no}: 非法 .su 行')
                rows.append((int(parts[1]), parts[0], parts[2].strip(), path, line_no))
    if not rows:
        raise ValueError('没有栈占用记录')
    for size, name, kind, path, line in sorted(rows, key=lambda r: (-r[0], r[1], r[3], r[4])):
        warning = '超限' if size > a.limit else '未超单帧阈值'
        if 'dynamic' in kind:
            warning += '；动态栈需核实上界' if 'bounded' not in kind.split(',') else '；动态栈带编译器上界，仍需核实调用链'
        print(f'{size} B {name} [{kind}] {warning}（{path}:{line}）')
    print('单帧排序不是任务总栈：需叠加调用链、递归、中断嵌套、上下文及库函数并在目标上验证。')


if __name__ == '__main__':
    try:
        main()
    except (OSError, UnicodeError, ValueError) as e:
        print(f'输入错误: {e}', file=sys.stderr)
        sys.exit(2)
