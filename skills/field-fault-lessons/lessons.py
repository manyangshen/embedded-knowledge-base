#!/usr/bin/env python3
"""按现场记录生成复盘骨架及分类统计。"""
import json
import sys
from collections import Counter


def main(path):
    records = json.load(open(path, encoding='utf-8'))['faults']
    if not isinstance(records, list) or not records:
        raise ValueError('faults 必须为非空数组')
    ids, cats, roots = set(), Counter(), Counter()
    for record in records:
        for key in ('id', 'category', 'root_cause', 'symptom', 'evidence'):
            if not isinstance(record[key], str) or not record[key].strip():
                raise ValueError(f'{key} 必须为非空字符串；未知须显式填写')
        ident = record['id'].strip()
        if ident in ids:
            raise ValueError('故障 ID 重复')
        ids.add(ident)
        cats[record['category'].strip()] += 1
        roots[record['root_cause'].strip()] += 1
        print(f"\n## {ident}\n- 现象：{record['symptom']}\n- 类别：{record['category']}\n- 根因分类：{record['root_cause']}\n- 证据：{record['evidence']}\n- 时间线与影响：待补充\n- 处置、验证、责任人与期限：待补充\n- 经验及预防措施：待补充")
    print('\n## 统计')
    for label, counter in (('故障类别', cats), ('根因分类', roots)):
        print(label + '：' + '；'.join(f'{k}={v}' for k, v in sorted(counter.items())))
    print(f'记录数：{len(records)}；未知分类不等于已证实根因。')


if __name__ == '__main__':
    try:
        if len(sys.argv) != 2:
            raise ValueError('用法：lessons.py 故障.json')
        main(sys.argv[1])
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f'输入错误：{exc}', file=sys.stderr)
        sys.exit(2)
