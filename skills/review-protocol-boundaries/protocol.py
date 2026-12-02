#!/usr/bin/env python3
"""检查示例协议帧及记录的异常处理行为。"""
import json
import sys


def crc16(data):
    crc = 0xFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = (crc >> 1) ^ (0xA001 if crc & 1 else 0)
    return crc


def main(path):
    data = json.load(open(path, encoding='utf-8'))
    frames = data['frames']
    if not isinstance(frames, list) or not frames:
        raise ValueError('frames 必须为非空数组')
    seen = set()
    for item in frames:
        name = item['name']
        if not isinstance(name, str) or not name or name in seen:
            raise ValueError('帧名称必须非空且唯一')
        seen.add(name)
        raw = item['hex']
        if not isinstance(raw, str):
            raise ValueError('hex 必须为字符串')
        try:
            frame = bytes.fromhex(raw)
        except ValueError as exc:
            raise ValueError(f'帧 {name} 的 hex 不是有效的十六进制字节串') from exc
        observed = item['observed']
        if observed not in ('接受', '拒绝', '未记录'):
            raise ValueError('observed 须为接受、拒绝或未记录')
        reasons = []
        if len(frame) != 4:
            reasons.append('长度错误')
        if len(frame) >= 2:
            if crc16(frame[:-2]) != int.from_bytes(frame[-2:], 'little'):
                reasons.append('CRC 错误')
        else:
            reasons.append('CRC 不足')
        if len(frame) == 4:
            if not 1 <= frame[0] <= 247:
                reasons.append('地址越界')
            if not 0 <= frame[1] <= 100:
                reasons.append('值越界')
        expected = '拒绝' if reasons else '接受'
        result = '待验证' if observed == '未记录' else ('一致' if observed == expected else '不一致')
        print(f"{name}：{','.join(reasons) if reasons else '帧有效'}；预期{expected}；观察{observed}；{result}")
    print('观察结果由输入提供，需用目标实现实测确认。')


if __name__ == '__main__':
    try:
        if len(sys.argv) != 2:
            raise ValueError('用法：protocol.py 输入.json')
        main(sys.argv[1])
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f'输入错误：{exc}', file=sys.stderr)
        sys.exit(2)
