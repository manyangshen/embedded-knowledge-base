#!/usr/bin/env python3
"""把提供了可执行步骤和判据的需求转换为测试表。"""
import json
import sys


def clean(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('文本字段必须非空')
    return value.strip().replace('|', '\\|').replace('\n', '<br>')


def main(path):
    data = json.load(open(path, encoding='utf-8'))
    requirements = data['requirements']
    if not isinstance(requirements, list) or not requirements:
        raise ValueError('requirements 必须为非空数组')
    print('| 用例 ID | 需求 ID | 前置条件 | 步骤 | 预期 | 判据 |')
    print('| --- | --- | --- | --- | --- | --- |')
    ids = set()
    for req in requirements:
        rid = clean(req['id'])
        cases = req['cases']
        if rid in ids or not isinstance(cases, list) or not cases:
            raise ValueError('需求 ID 重复或 cases 为空')
        ids.add(rid)
        for i, case in enumerate(cases, 1):
            steps = case['steps']
            if not isinstance(steps, list) or not steps:
                raise ValueError('steps 必须为非空数组')
            step_text = '<br>'.join(f'{n}. {clean(s)}' for n, s in enumerate(steps, 1))
            print(f"| {rid}-T{i:02d} | {rid} | {clean(case['setup'])} | {step_text} | {clean(case['expected'])} | {clean(case['criterion'])} |")


if __name__ == '__main__':
    try:
        if len(sys.argv) != 2:
            raise ValueError('用法：plan.py 需求.json')
        main(sys.argv[1])
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f'输入错误：{exc}', file=sys.stderr)
        sys.exit(2)
