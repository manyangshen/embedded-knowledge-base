#!/usr/bin/env python3
"""对预先归一化到 0–1 的效用值进行加权并逐项扰动权重。"""
import json
import math
import sys


def main(path):
    with open(path, encoding='utf-8') as f:
        data = json.load(f)
    weights, candidates = data['weights'], data['candidates']
    if not weights or len(candidates) < 2 or len({c['name'] for c in candidates}) != len(candidates):
        raise ValueError('需要非空权重和至少两个名称不同的候选')
    def number(x):
        if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x):
            raise ValueError('权重及评分必须为有限数值')
        return x
    if any(number(w) < 0 for w in weights.values()) or sum(weights.values()) <= 0:
        raise ValueError('权重非负且总和必须大于零')
    for c in candidates:
        if not c['name'] or set(c['scores']) != set(weights):
            raise ValueError('候选名称或指标不完整')
        if any(not 0 <= number(v) <= 1 for v in c['scores'].values()):
            raise ValueError('评分必须处于 0 到 1')
    def ranking(w):
        total = sum(w.values())
        return sorted(((sum(w[k] * c['scores'][k] for k in w) / total, c['name']) for c in candidates), key=lambda x: (-x[0], x[1]))
    base = ranking(weights)
    for i, (score, name) in enumerate(base, 1):
        print(f'{i}. {name}: {score:.4f}')
    print('敏感性：每次将单项原始权重增加 20%，其余不变并重新归一化；零权重无法按比例扰动。')
    for k, v in weights.items():
        if v == 0:
            print(f'{k}: 零权重，未扰动')
            continue
        w = dict(weights)
        w[k] *= 1.2
        result = ranking(w)
        print(f"{k}: 第一名 {result[0][1]}，{'发生变化或并列排序变化' if result[0][1] != base[0][1] else '未变化'}")


if __name__ == '__main__':
    try:
        if len(sys.argv) != 2:
            raise ValueError('用法: score.py 输入.json')
        main(sys.argv[1])
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as e:
        print(f'输入错误: {e}', file=sys.stderr)
        sys.exit(2)
