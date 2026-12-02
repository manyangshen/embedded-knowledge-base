#!/usr/bin/env python3
"""读取同一观测窗口的合成 JSON 计数，输出各层排查线索。"""
import json
import sys

FIELDS = {'link_down', 'reconnects', 'dhcp_failures', 'ack_timeouts',
          'send_queue_full', 'application_errors', 'sleep_aligned_disconnects'}


def main():
    try:
        data = json.load(sys.stdin)
        if not isinstance(data, dict):
            raise ValueError('输入必须是 JSON 对象')
        unknown = set(data) - FIELDS
        if unknown:
            raise ValueError('未知字段：' + ', '.join(sorted(unknown)))
        for key, value in data.items():
            if type(value) is not int or value < 0:
                raise ValueError(f'{key} 必须是非负整数增量')
    except (ValueError, OSError) as error:
        print(f'输入错误：{error}', file=sys.stderr)
        return 2
    rules = [
        (('link_down',), '物理链路：链路断开事件增加。下一步：检查网线或无线信号、接口供电和驱动日志。'),
        (('reconnects',), '连接恢复：重连计数增加。下一步：对齐断开时刻，区分链路重连与应用重连。'),
        (('dhcp_failures',), 'IP/DHCP：租约获取或续租失败增加。下一步：检查地址、租约、服务器及 DHCP 报文。'),
        (('ack_timeouts', 'send_queue_full'), 'TCP：ACK 超时或发送队列满增加。下一步：检查队列、重传和双端抓包，确认对端及路径。'),
        (('application_errors',), '应用协议：协议错误增加。下一步：保存错误码与请求响应，检查认证、格式和服务端日志。'),
        (('sleep_aligned_disconnects',), '电源/休眠：断连与休眠唤醒时间对齐。下一步：检查电源状态和网络设备恢复时序。'),
    ]
    findings = [message for keys, message in rules if any(data.get(k, 0) > 0 for k in keys)]
    if findings:
        print('\n'.join(findings))
        print('以上是同时段计数线索，不能单独证明根因；缺省字段为未知。')
    else:
        print('证据不足：记录链路、地址与租约、队列、ACK、协议错误和休眠时间线；缺省字段为未知。')
    return 0


if __name__ == '__main__':
    sys.exit(main())
