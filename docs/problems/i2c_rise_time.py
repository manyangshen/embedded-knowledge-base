#!/usr/bin/env python3
"""按一阶 RC 模型估算 I2C 30% 至 70% 上升时间。"""
import argparse
import math


def positive(value):
    try:
        number = float(value)
    except ValueError:
        raise argparse.ArgumentTypeError('必须是正的有限数') from None
    if not math.isfinite(number) or number <= 0:
        raise argparse.ArgumentTypeError('必须是正的有限数')
    return number


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rp-kohm', type=positive, required=True, help='等效上拉电阻，kΩ')
    parser.add_argument('--cb-pf', type=positive, required=True, help='总线总电容，pF')
    args = parser.parse_args()
    rise_ns = 0.8473 * args.rp_kohm * args.cb_pf
    print(f'输入: Rp={args.rp_kohm:g} kΩ, Cb={args.cb_pf:g} pF')
    print(f'估算上升时间: {rise_ns:.2f} ns')
    for name, limit in (('标准模式', 1000), ('快速模式', 300), ('快速模式+', 120)):
        max_rp = limit / (0.8473 * args.cb_pf)
        print(f'{name}: 上升时间上限={limit} ns, 最大 Rp={max_rp:.3f} kΩ, 估算{ "不超限" if rise_ns <= limit else "超限" }')
    print('仅上升时间估算；仍须校核低电平灌电流、电平、其他时序与器件手册并实测。')


if __name__ == '__main__':
    main()
