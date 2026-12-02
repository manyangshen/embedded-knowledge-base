#!/usr/bin/env python3
"""读取最小值或最大值约束，按同单位计算绝对裕量。"""
import csv
import math
import sys


def main(path):
    with open(path, encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise ValueError('CSV 没有数据行')
    required = {'parameter', 'unit', 'direction', 'limit', 'actual', 'source'}
    if not required.issubset(rows[0]):
        raise ValueError('缺少字段: ' + ', '.join(sorted(required - set(rows[0]))))
    for r in rows:
        if not all(r.get(k, '').strip() for k in required):
            raise ValueError('字段不得为空')
        limit, actual = float(r['limit']), float(r['actual'])
        if not all(map(math.isfinite, (limit, actual))) or r['direction'] not in ('min', 'max'):
            raise ValueError('限值必须有限且 direction 只能为 min 或 max')
        margin = actual - limit if r['direction'] == 'min' else limit - actual
        print(f"{r['parameter']}: {r['direction']}={limit:g} {r['unit']}, 实际={actual:g}, 裕量={margin:g} {r['unit']}, {'合格' if margin >= 0 else '不合格'}；来源={r['source']}")


if __name__ == '__main__':
    try:
        if len(sys.argv) != 2:
            raise ValueError('用法: constraints.py 输入.csv')
        main(sys.argv[1])
    except (OSError, ValueError, csv.Error) as e:
        print(f'输入错误: {e}', file=sys.stderr)
        sys.exit(2)
