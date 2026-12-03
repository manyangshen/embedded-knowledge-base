#!/usr/bin/env python3
"""Summarize cohort return counts, overall and by hardware revision."""
import argparse
import csv
from collections import defaultdict
from datetime import date
from pathlib import Path


def analyze_rows(rows):
    groups = defaultdict(lambda: [0, 0])
    seen = set()
    windows = set()
    for row in rows:
        fw, hw = row['firmware'].strip(), row['hardware'].strip()
        n, returns = int(row['observed']), int(row['returns'])
        start, end = date.fromisoformat(row['window_start']), date.fromisoformat(row['window_end'])
        if not fw or not hw or n <= 0 or not 0 <= returns <= n or start > end or (fw, hw) in seen:
            raise ValueError('invalid or duplicate cohort')
        seen.add((fw, hw))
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
    with open(path, newline='', encoding='utf-8') as f:
        return analyze_rows(csv.DictReader(f))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('csv', nargs='?', type=Path, default=Path(__file__).resolve().parent / 'data/repair-simpson.csv')
    a = p.parse_args()
    try:
        (start, end), groups, totals = analyze(a.csv)
    except (ValueError, KeyError, OSError) as exc:
        p.error(str(exc))
    print(f'observation window: {start} to {end} inclusive')
    for (fw, hw), (r, n) in sorted(groups.items()):
        print(f'hardware={hw} firmware={fw}: returns={r}/{n} ({100*r/n:.1f}%)')
    for fw, (r, n) in sorted(totals.items()):
        print(f'overall firmware={fw}: returns={r}/{n} ({100*r/n:.1f}%)')
    print('Counts are descriptive; compare within hardware and collect exposure, follow-up and failure-mode data before causal claims.')


if __name__ == '__main__':
    main()
