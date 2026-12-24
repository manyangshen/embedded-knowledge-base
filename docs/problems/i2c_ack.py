"""逐段核对普通七位 I2C 解码记录。输入已经解码，不从电压推断数据位。"""
import re


def analyze_trace(text):
    """返回各段的观测和下一步。整笔校验通过后才交给调用者输出。"""
    tokens = text.upper().split()
    if tokens[:1] != ['S'] or tokens[-1:] != ['P']:
        raise ValueError('请提供从 S 到 P 的一笔完整事务，重复起始写作 Sr。')

    results = []
    clocks = 0
    i = 1
    while True:
        pairs = []
        while tokens[i] not in ('SR', 'P'):
            if not re.fullmatch(r'[0-9A-F]{2}', tokens[i]):
                raise ValueError('线上字节须为两位十六进制数，地址字节含方向位。')
            if tokens[i + 1] not in ('A', 'N'):
                raise ValueError('每个字节后须有 A 或 N，缺拍、超时或未知应答请回看波形。')
            if pairs and pairs[-1][1] == 'N':
                raise ValueError('此格式中 NACK 后只能接 Sr 或 P，请核对捕获边界。')
            clocks += 9
            pairs.append((int(tokens[i], 16), tokens[i + 1], clocks))
            i += 2
        if not pairs:
            raise ValueError('每段 S 或 Sr 后都需要地址字节和应答。')
        results.append(describe_segment(len(results) + 1, pairs))
        if tokens[i] == 'P':
            if i != len(tokens) - 1:
                raise ValueError('一次只分析一笔事务，P 后不能有其他内容。')
            return results
        i += 1


def describe_segment(number, pairs):
    first, ack, address_clock = pairs[0]
    address, read = first >> 1, first & 1
    if not 0x08 <= address <= 0x77:
        raise ValueError('保留地址、特殊格式及十位寻址超出本练习范围。')
    prefix = f'第 {number} 段 0x{address:02X} {"读" if read else "写"}，第 {address_clock} 拍地址'
    if ack == 'N':
        return (prefix + ' NACK，未观察到目标应答。',
                '先核对线上地址与 API 的移位约定，再查供电、就绪时间及重复起始顺序。')
    prefix += ' ACK'
    count = len(pairs) - 1
    _, last_ack, clock = pairs[-1]
    if read:
        if not count:
            raise ValueError('读地址 ACK 后缺少数据字节，请核对捕获是否完整。')
        if last_ack == 'A':
            return (prefix + f'，第 {clock} 拍末字节仍是 ACK，未见预期的读结束 NACK。',
                    '回看主机接收长度、最后一字节应答设置和结束边界的原始波形。')
        return (prefix + f'，读 {count} 字节，第 {clock} 拍主机 NACK，符合读结束时序。',
                '对照请求长度与返回值，确认是否提前结束。末字节 NACK 不计入地址失败。')
    if last_ack == 'N':
        return (prefix + f'，第 {clock} 拍写数据 NACK（第 {count} 个数据字节）。',
                '对照手册检查该字节的命令、长度、写保护和设备忙窗口。')
    return (prefix + (f'，{count} 个写数据字节均 ACK。' if count else '，本段仅有地址。'),
            '对照设备手册核实命令序列，ACK 不能证明写入已生效。')
