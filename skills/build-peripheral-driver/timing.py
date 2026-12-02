#!/usr/bin/env python3
"""基于调用者给出的硬件分频候选及总线测量值检查时序。"""
import json
import math
import sys


def main(path):
    with open(path, encoding='utf-8') as f:
        d = json.load(f)
    def pos(x):
        if isinstance(x, bool) or not isinstance(x, (float, int)) or not math.isfinite(x) or x <= 0:
            raise ValueError('频率、分频和时序限值必须是正的有限数')
        return x
    for bus in ('i2c', 'spi', 'uart'):
        x = d[bus]
        clock, target = pos(x['clock_hz']), pos(x['target_hz'])
        divisors = x['divisors']
        if not divisors:
            raise ValueError('分频候选不能为空')
        for div in divisors:
            pos(div)
        if bus == 'uart':
            div = min(divisors, key=lambda a: (abs(clock / a - target), a))
            actual = clock / div
            tolerance = pos(x['max_error_percent'])
            error = (actual / target - 1) * 100
            print(f'UART: 分频={div:g}, 波特率={actual:.3f}, 误差={error:+.3f}%, ' + ('合格' if abs(error) <= tolerance else '不合格'))
        else:
            # 速率不得超过目标，避免选择超出外设最大频率的值。
            valid = [a for a in divisors if clock / a <= target]
            if valid:
                div = min(valid)
                print(f'{bus.upper()}: 分频={div:g}, 频率={clock/div:.3f} Hz，频率合格')
            else:
                print(f'{bus.upper()}: 无不超过目标频率的分频，频率不合格')
            for field in ('setup', 'hold'):
                measured = x[field + '_ns']
                if isinstance(measured, bool) or not isinstance(measured, (float, int)) or not math.isfinite(measured) or measured < 0:
                    raise ValueError('测量的建立/保持时间必须为非负有限数')
                limit = x['min_' + field + '_ns']
                if bus == 'i2c' and field == 'hold':
                    if isinstance(limit, bool) or not isinstance(limit, (float, int)) or not math.isfinite(limit) or limit < 0:
                        raise ValueError('I2C 保持时间下限必须为非负有限数')
                else:
                    limit = pos(limit)
                print(f"  {field}: {measured:g} ns，最低 {limit:g} ns，{'合格' if measured >= limit else '不合格'}")
                if bus == 'i2c' and field == 'hold' and limit == 0:
                    print('  注意：零下限须结合 UM10204 表注、具体器件要求及实际波形核验；此处仅比较数值。')


if __name__ == '__main__':
    try:
        if len(sys.argv) != 2:
            raise ValueError('用法: timing.py 输入.json')
        main(sys.argv[1])
    except (OSError, ValueError, KeyError, TypeError, ZeroDivisionError, json.JSONDecodeError) as e:
        print(f'输入错误: {e}', file=sys.stderr)
        sys.exit(2)
