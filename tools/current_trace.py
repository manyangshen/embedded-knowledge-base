#!/usr/bin/env python3
"""按连续采样区间积分，可选对比未滤波抽取的不同起始相位。"""
import argparse
import csv
from pathlib import Path
import re


FIELDS = ('start_us', 'end_us', 'current_ua')


def analyze(rows, stride=1):
    """current_ua 是区间均值。返回精确的总时间、总电荷及各相位的估计均值。"""
    if stride < 1:
        raise ValueError('抽取步长须为正整数')
    previous = width = None
    charge_pc = duration_us = 0
    samples = []
    for n, row in enumerate(rows, 2):
        if (set(row) != set(FIELDS) or
                any(not re.fullmatch(r'[0-9]{1,20}', (row[key] or '').strip()) for key in FIELDS)):
            raise ValueError(f'第 {n} 行需要三列非负整数，每列最多 20 位')
        start, end, current = (int(row[key]) for key in FIELDS)
        if end <= start or (previous is not None and start != previous):
            raise ValueError(f'第 {n} 行区间须为正时长，且不能有空洞、重叠或倒序')
        if stride > 1 and width is not None and end - start != width:
            raise ValueError('相位对照只适用于等长采样区间')
        width = end - start
        previous = end
        duration_us += width
        charge_pc += current * width
        samples.append(current)
    if not samples or len(samples) % stride:
        raise ValueError('样本数必须非零且能被抽取步长整除')
    means = []
    if stride > 1:
        for phase in range(stride):
            subset = samples[phase::stride]
            means.append(sum(subset) / len(subset))
    return duration_us, charge_pc, means


def summary(duration_us, charge_pc):
    return (f'时长 {duration_us} µs，电荷 {charge_pc / 1000:.3f} nC，'
            f'平均电流 {charge_pc / duration_us:.3f} µA')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv', type=Path, help='CSV 表头 start_us,end_us,current_ua')
    parser.add_argument('--stride', type=int, default=1, help='每 N 个区间只保留一个，默认只做积分')
    args = parser.parse_args()
    try:
        with args.csv.open(encoding='utf-8-sig', newline='') as stream:
            reader = csv.DictReader(stream, strict=True)
            if sorted(reader.fieldnames or []) != sorted(FIELDS):
                raise ValueError('应恰好包含 start_us,end_us,current_ua 三列')
            duration, charge, means = analyze(reader, args.stride)
    except (OSError, csv.Error, ValueError) as error:
        parser.error(str(error))
    print(summary(duration, charge))
    for phase, mean in enumerate(means):
        print(f'起始偏移 {phase} 个区间，每 {args.stride} 个取一项，估计均值 {mean:.3f} µA')


if __name__ == '__main__':
    main()
