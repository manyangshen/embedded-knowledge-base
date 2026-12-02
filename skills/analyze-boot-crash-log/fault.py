#!/usr/bin/env python3
"""解码常见 Cortex-M CFSR/HFSR，地址仅在有效位设置时使用。"""
import argparse

CFSR = {0: ('IACCVIOL', '检查取指地址和 MPU 权限'), 1: ('DACCVIOL', '检查数据访问地址和 MPU 权限'), 3: ('MUNSTKERR', '检查异常返回时栈和 MPU'), 4: ('MSTKERR', '检查异常入栈时栈和 MPU'), 5: ('MLSPERR', '检查浮点延迟压栈和 MPU'), 7: ('MMARVALID', 'MMFAR 有效'), 8: ('IBUSERR', '检查取指总线和存储映射'), 9: ('PRECISERR', '检查故障指令及有效 BFAR'), 10: ('IMPRECISERR', '检查较早的缓冲写入和总线'), 11: ('UNSTKERR', '检查异常返回时栈和总线'), 12: ('STKERR', '检查异常入栈时栈和总线'), 13: ('LSPERR', '检查浮点延迟压栈和总线'), 15: ('BFARVALID', 'BFAR 有效'), 16: ('UNDEFINSTR', '检查指令和代码完整性'), 17: ('INVSTATE', '检查 Thumb 状态及跳转地址'), 18: ('INVPC', '检查异常返回值和栈'), 19: ('NOCP', '检查协处理器/FPU 配置'), 24: ('UNALIGNED', '检查非对齐访问'), 25: ('DIVBYZERO', '检查除数和陷阱配置')}
HFSR = {1: ('VECTTBL', '检查异常向量表读取'), 30: ('FORCED', '检查 CFSR 中升级的可配置故障'), 31: ('DEBUGEVT', '检查调试事件及目标架构')}


def hex32(s):
    try:
        if not s.lower().startswith('0x'):
            raise ValueError()
        n = int(s, 16)
        if not 0 <= n <= 0xffffffff:
            raise ValueError()
        return n
    except ValueError:
        raise argparse.ArgumentTypeError('需要 0x 开头的 32 位十六进制值')


def main():
    p = argparse.ArgumentParser(description='解码 Cortex-M 常见故障位；以具体内核手册为准')
    for name in ('cfsr', 'hfsr', 'bfar', 'mmfar'):
        p.add_argument('--' + name, required=True, type=hex32)
    a = p.parse_args()
    for name, value, table in [('CFSR', a.cfsr, CFSR), ('HFSR', a.hfsr, HFSR)]:
        print(f'{name}=0x{value:08X}')
        for bit, (label, advice) in table.items():
            if value & (1 << bit):
                print(f'  位 {bit} {label}: {advice}')
        unknown = value & ~sum(1 << b for b in table)
        if unknown:
            print(f'  未解码位: 0x{unknown:08X}；核对目标内核手册')
    for name, val, flag in [('BFAR', a.bfar, 15), ('MMFAR', a.mmfar, 7)]:
        print(f'{name}=0x{val:08X}: ' + ('有效' if a.cfsr & (1 << flag) else '有效位未置位，不能据此定位'))
    print('结合堆叠 PC/LR、构建符号、复位原因和现场日志；不可仅凭故障位断定根因。')


if __name__ == '__main__':
    main()
