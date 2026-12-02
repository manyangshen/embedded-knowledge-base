#!/usr/bin/env python3
"""从标准输入读取 JSON，计算互斥状态的周期电荷与理想续航。"""
import json
import math
import sys


def number(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
        raise ValueError(f"{name}必须是有限的非负数字")
    return float(value)


def main():
    data = json.load(sys.stdin)
    if not isinstance(data, dict) or not isinstance(data.get('states'), list) or not data['states']:
        raise ValueError('需要非空 states 数组')
    capacity = number(data.get('battery_capacity_mah'), '电池容量 mAh')
    states = []
    for state in data['states']:
        if not isinstance(state, dict) or not isinstance(state.get('name'), str) or not state['name'].strip():
            raise ValueError('每个状态需要非空 name')
        current = number(state.get('current_ma'), '状态电流 mA')
        seconds = number(state.get('duration_s'), '持续时间 s')
        states.append((state['name'], current, seconds, current * seconds / 3600))
    duration = sum(s[2] for s in states)
    if duration <= 0:
        raise ValueError('总周期必须大于零')
    charge = sum(s[3] for s in states)
    average = charge * 3600 / duration
    if not all(math.isfinite(x) for x in (duration, charge, average)):
        raise ValueError('计算结果超出数值范围')
    for name, _, _, contribution in states:
        print(f'状态 {name}：每周期电荷 {contribution:.9f} mAh')
    print(f'周期：{duration:.3f} s；每周期总电荷：{charge:.9f} mAh')
    print(f'平均电流：{average:.9f} mA')
    print(f'理想续航：{capacity / average:.3f} 小时' if average else '理想续航：平均电流为零，无法给出有限估计')
    largest = max(s[3] for s in states)
    print('最大电荷贡献状态：' + '、'.join(s[0] for s in states if s[3] == largest))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, TypeError, OverflowError) as exc:
        print(f'输入错误：{exc}', file=sys.stderr)
        sys.exit(2)
