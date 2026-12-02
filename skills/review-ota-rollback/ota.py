#!/usr/bin/env python3
"""逐个状态模拟掉电后重复恢复，检查能否到达声明的安全状态。"""
import json
import sys


def main(path):
    data = json.load(open(path, encoding='utf-8'))
    states, safe, recovery = data['states'], data['safe_states'], data['recovery']
    if (not isinstance(states, list) or not states or any(not isinstance(s, str) or not s for s in states)
            or len(set(states)) != len(states) or not isinstance(safe, list) or not safe
            or any(s not in states for s in safe) or not isinstance(recovery, dict)):
        raise ValueError('states、safe_states 或 recovery 无效')
    if any(k not in states or (v is not None and v not in states) for k, v in recovery.items()):
        raise ValueError('恢复映射含未知状态')
    failures = 0
    for start in states:
        current, path_seen = start, []
        while current not in safe and current not in path_seen:
            path_seen.append(current)
            current = recovery.get(current)
            if current is None:
                break
        if current in safe:
            path_seen.append(current)
            print(f"{start}：{' → '.join(path_seen)}；可恢复")
        else:
            failures += 1
            reason = '缺少恢复路径' if current is None else f'出现循环 {current}'
            print(f"{start}：{' → '.join(path_seen)}；不完备：{reason}")
    print(f'检查 {len(states)} 个状态；不完备 {failures} 个；安全状态及转换由输入声明。')


if __name__ == '__main__':
    try:
        if len(sys.argv) != 2:
            raise ValueError('用法：ota.py 状态机.json')
        main(sys.argv[1])
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f'输入错误：{exc}', file=sys.stderr)
        sys.exit(2)
