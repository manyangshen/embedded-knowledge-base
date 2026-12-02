#!/usr/bin/env python3
"""单核固定优先级抢占式响应时间分析，阻塞上界由输入提供。"""
import json
from fractions import Fraction
import math
import sys


def main(path):
    with open(path, encoding='utf-8') as f:
        tasks = json.load(f)['tasks']
    if not tasks:
        raise ValueError('任务列表为空')
    names, priorities = set(), set()
    for t in tasks:
        if not isinstance(t['name'], str) or not t['name'] or t['name'] in names:
            raise ValueError('任务名称须非空且唯一')
        names.add(t['name'])
        p = t['priority']
        if isinstance(p, bool) or not isinstance(p, int) or p in priorities:
            raise ValueError('优先级须为互不相同的整数')
        priorities.add(p)
        for k in ('period', 'execution', 'deadline', 'blocking'):
            v = t[k]
            if isinstance(v, bool) or not isinstance(v, (float, int)) or not math.isfinite(v) or v < 0 or (k != 'blocking' and v == 0):
                raise ValueError(f'{k} 必须为有限正数，blocking 可为零')
        if t['deadline'] > t['period']:
            raise ValueError('仅支持截止期不大于周期的任务')
        for k in ('period', 'execution', 'deadline', 'blocking'):
            t[k] = Fraction(str(t[k]))
    tasks.sort(key=lambda t: t['priority'])
    print('假设：单核、独立周期/最小间隔任务、固定优先级全抢占、同步释放；数值单位一致；优先级数字越小越高。')
    for i, t in enumerate(tasks):
        r = t['execution'] + t['blocking']
        iterations = 0
        while r <= t['deadline']:
            iterations += 1
            if iterations > 100000:
                raise ValueError('迭代次数超过上限，无法判定；请检查输入和模型')
            new = t['execution'] + t['blocking'] + sum(math.ceil(r / h['period']) * h['execution'] for h in tasks[:i])
            if new == r:
                break
            r = new
        print(f"{t['name']}: 输入阻塞上界={float(t['blocking']):g}, 响应时间{'下界' if r > t['deadline'] else ''}={float(r):g}, 截止期={float(t['deadline']):g}, {'不满足判据' if r > t['deadline'] else '可调度'}")
    print('阻塞上界由资源协议和最长临界区另行论证；中断开销、抖动及其他干扰须计入输入或另行分析。')


if __name__ == '__main__':
    try:
        if len(sys.argv) != 2:
            raise ValueError('用法: rta.py 输入.json')
        main(sys.argv[1])
    except (OSError, ValueError, KeyError, TypeError, OverflowError, json.JSONDecodeError) as e:
        print(f'输入错误: {e}', file=sys.stderr)
        sys.exit(2)
