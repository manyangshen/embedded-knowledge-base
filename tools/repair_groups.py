#!/usr/bin/env python3
"""Summarize cohort return counts, overall and by hardware revision."""
import argparse
import csv
from collections import defaultdict
from datetime import date
from fractions import Fraction
from pathlib import Path

REQUIRED = {'firmware', 'hardware', 'observed', 'returns', 'window_start', 'window_end'}


def analyze_rows(rows):
    groups = {}
    windows = set()
    for line, row in enumerate(rows, 2):
        if None in row or None in row.values() or not REQUIRED.issubset(row):
            raise ValueError(f'第 {line} 行字段缺失或列数不符')
        fw, hw = row['firmware'].strip(), row['hardware'].strip()
        n, returns = int(row['observed']), int(row['returns'])
        start, end = date.fromisoformat(row['window_start']), date.fromisoformat(row['window_end'])
        if not fw or not hw or n <= 0 or not 0 <= returns <= n or start > end or (fw, hw) in groups:
            raise ValueError('invalid or duplicate cohort')
        windows.add((start, end))
        groups[(fw, hw)] = [returns, n]
    if not groups or len(windows) != 1:
        raise ValueError('cohorts must share one nonempty observation window')
    totals = defaultdict(lambda: [0, 0])
    for (fw, _), (r, n) in groups.items():
        totals[fw][0] += r
        totals[fw][1] += n
    return windows.pop(), groups, totals


def analyze(path):
    with open(path, newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f, strict=True)
        fields = reader.fieldnames or []
        if not all(field.strip() for field in fields) or len(set(fields)) != len(fields) or not REQUIRED.issubset(fields):
            raise ValueError('表头需包含六个必要字段，不允许空列名或重复列名')
        return analyze_rows(reader)


def standardized_rates(groups):
    """Direct standardization to the pooled hardware mix. Never fill a missing cell."""
    firmware = set()
    counts = defaultdict(int)
    for (fw, hw), (_, n) in groups.items():
        firmware.add(fw)
        counts[hw] += n
    if len(firmware) < 2 or len(counts) < 2:
        raise ValueError('需要至少两种固件和两种硬件才能比较不同的硬件构成')
    total = sum(counts.values())
    weights = {hw: Fraction(counts[hw], total) for hw in sorted(counts)}
    rates = {}
    for fw in sorted(firmware):
        rate = Fraction(0)
        for hw, weight in weights.items():
            if (fw, hw) not in groups:
                raise ValueError(f'缺少固件={fw} 硬件={hw} 的分母和返修数，不能按零返修处理')
            r, n = groups[fw, hw]
            rate += weight * Fraction(r, n)
        rates[fw] = rate
    return weights, rates


def mix_summary(groups):
    try:
        weights, rates = standardized_rates(groups)
    except ValueError as exc:
        return f'未做硬件构成标准化。{exc}。'
    mix = '、'.join(f'{hw}={float(weight):.1%}' for hw, weight in weights.items())
    result = '、'.join(f'{fw}={float(rate):.1%}' for fw, rate in rates.items())
    return f'按合并样本的硬件构成（{mix}）加权，标准化返修比例为 {result}。仅作描述性比较。'


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('csv', nargs='?', type=Path, default=Path(__file__).resolve().parent / 'data/repair-simpson.csv')
    a = p.parse_args()
    try:
        (start, end), groups, totals = analyze(a.csv)
    except (ValueError, csv.Error, OSError) as exc:
        p.error(str(exc))
    print(f'observation window: {start} to {end} inclusive')
    for (fw, hw), (r, n) in sorted(groups.items()):
        print(f'hardware={hw} firmware={fw}: returns={r}/{n} ({100*r/n:.1f}%)')
    for fw, (r, n) in sorted(totals.items()):
        print(f'overall firmware={fw}: returns={r}/{n} ({100*r/n:.1f}%)')
    print(mix_summary(groups))
    print('Counts are descriptive; compare within hardware and collect exposure, follow-up and failure-mode data before causal claims.')


if __name__ == '__main__':
    main()
