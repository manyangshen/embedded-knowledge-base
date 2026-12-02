#!/usr/bin/env python3
"""比较简单配置项和对象宏，输出需人工确认的迁移风险。"""
import re
import sys

PATTERN = re.compile(r'^\s*(?:#\s*define\s+([A-Za-z_]\w*)\s+(.+?)|([A-Za-z_]\w*)\s*=\s*(.*?))\s*$')


def read(path):
    values = {}
    for number, line in enumerate(open(path, encoding='utf-8'), 1):
        line = line.strip()
        if not line or line.startswith(('//', '/*', '*', ';')):
            continue
        match = PATTERN.fullmatch(line)
        if not match:
            raise ValueError(f'{path}:{number} 不支持的语法')
        key = match.group(1) or match.group(3)
        value = match.group(2) if match.group(1) else match.group(4)
        if not value or key in values:
            raise ValueError(f'{path}:{number} 空值或重复键 {key}')
        values[key] = value
    return values


def main(old_path, new_path):
    old, new = read(old_path), read(new_path)
    changes = 0
    for key in sorted(old.keys() | new.keys()):
        if old.get(key) == new.get(key):
            continue
        changes += 1
        if key not in old:
            print(f'新增 {key}：{new[key]}；风险：确认默认值与兼容性')
        elif key not in new:
            print(f'删除 {key}：{old[key]}；风险：检查引用与替代项')
        else:
            print(f'修改 {key}：{old[key]} → {new[key]}；风险：确认行为、持久数据和回退兼容性')
    print(f'变更项：{changes}；风险标记为待人工评估，未展开宏或条件编译。')


if __name__ == '__main__':
    try:
        if len(sys.argv) != 3:
            raise ValueError('用法：diff.py 旧文件 新文件')
        main(*sys.argv[1:])
    except (OSError, ValueError, TypeError) as exc:
        print(f'输入错误：{exc}', file=sys.stderr)
        sys.exit(2)
