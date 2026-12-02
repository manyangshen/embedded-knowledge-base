#!/usr/bin/env python3
"""从标准输入或文件读取日志和人工采集的状态，输出排查线索。"""
import argparse
import re
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file', nargs='?', type=Path, help='日志文本文件；省略时读标准输入')
    args = parser.parse_args()
    try:
        data = args.file.read_text(encoding='utf-8') if args.file else sys.stdin.read()
    except (OSError, UnicodeError) as error:
        print(f'读取失败：{error}', file=sys.stderr)
        return 2
    findings = []
    if re.search(r'compatible\s*(?:mismatch|不匹配)', data, re.I):
        findings.append('设备树匹配层：compatible 不匹配。下一步：比较运行中设备树、目标驱动匹配表及绑定文档。')
    if re.search(r'-EPROBE_DEFER|(?:probe|error|err)[^\n]*(?<!\d)-517\b', data, re.I):
        findings.append('驱动 probe 层：探测被延迟。下一步：检查 deferred 设备列表及电源、时钟等供应者和引用。')
    if re.search(r'(?:module|模块)[^\n]*(?:not loaded|未加载|未自动加载)', data, re.I):
        findings.append('驱动加载层：模块未加载。下一步：核对内建配置、模块版本、modalias 和自动加载机制。')
    if (re.search(r'probe\s+(?:success|succeeded|成功)', data, re.I)
            and re.search(r'(?:/dev[^\n]*(?:missing|absent|不存在|缺失)|(?:missing|absent|不存在|缺失)[^\n]*/dev)', data, re.I)):
        findings.append('用户接口层：probe 成功但 /dev 节点缺失。下一步：确认驱动是否应创建节点，再查设备号、devtmpfs 和 udev。')
    if findings:
        print('\n'.join(findings))
        print('以上是文本线索，需结合实际设备、时间和系统状态核实；多项线索可能并存。')
    else:
        print('证据不足：依次保存启动日志、实际设备树、总线设备与 driver 链接、模块状态和用户接口。')
    return 0


if __name__ == '__main__':
    sys.exit(main())
