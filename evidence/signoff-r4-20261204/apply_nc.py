"""Apply round 4 NC decisions to the checked R3 ERC objects."""
import csv
import json
import re
import sys
import uuid
from pathlib import Path

DG = 'NVIDIA DG-10931-001 v1.5'
V5 = '产品 requirements/v5-frozen-design-input.md'
CAM = (f'{DG} p.60 §10、p.67 图 12-1、p.77 表 14-1；{V5}:5–7',
       '最小功能集省略摄像头和相机总线复用。该脚是模块侧上拉的 3.3 V I²C，两腿一并悬空。')
LED = (f'NVIDIA SP-11324-001 v1.3 p.14 表 2-7 J11.10；{V5}:6；本轮最小功能决策',
       '最小 NVMe 功能集省略活动灯，采用 NVIDIA x4 参考插座的未用处理。SSD 定版须验证兼容此端接。')
I2C = (f'{DG} pp.66–67 §12.1、p.76 表 13-2、p.77 表 14-1；{V5}:5–7',
       '最小功能集未分配 I²C 扩展/外设，按模块未用 I²C 规则将同一总线两脚一并悬空。')
I2C2 = (f'{DG} p.12 §4.5、p.67 图 12-1、p.77 表 14-1；{V5}:5–7',
        '省略参考板 ID EEPROM 及此总线的扩展外设，按未用 I²C 规则将两脚一并悬空。')
UART_FLOW = (f'{DG} pp.70–71 §12.3 表 12-7/12-8、p.77 表 14-1；{V5}:7；本轮 UART 分配',
             '保留 UART0 TX/RX 作为最低功能外部 TTL 数据口。该口只用双线数据，省略硬件流控，不复用此脚作 GPIO。')
UART1 = (f'{DG} pp.70–71 §12.3 表 12-7/12-8、p.77 表 14-1；{V5}:7；本轮 UART 分配',
         '外部 3.3 V TTL UART 数据口分配给 UART0，UART1 整组未用且不作为 GPIO。')
UART2 = (f'{DG} pp.73–74 §12.6、p.77 表 14-1；{V5}:5–7；本轮 UART 分配',
         '最小功能采用 USB0 调试/恢复及独立 UART0 数据，省略额外 UART2 早期串口控制台。')
RTC = (f'{DG} p.15 表 6-1，J15.235；{V5}:5–7；产品 requirements/v6-product-contract.md 主线与掉电验收',
       '最小版以记录 ID、长度和 CRC 验证恢复，不依赖断电走时。表 6-1 将 RTC 后备电源列为可选；省略后备电池和连接，断电后计时需由系统重新建立。')
DECISIONS = {num: reason for ids, reason in [
    ((126, 128), CAM), ((156,), LED), ((102, 104, 106, 108), I2C),
    ((144, 146), I2C2), ((63, 65), UART_FLOW), ((118, 120), UART1), ((148, 150), UART2), ((147,), RTC),
] for num in ids}

def report_objects(filename):
    with open(filename) as stream:
        for sheet in json.load(stream)['sheets']:
            for violation in sheet['violations']:
                yield (sheet['uuid_path'], violation['type'], violation['severity'],
                       tuple((item['uuid'], item['description'], item['pos']['x'], item['pos']['y'])
                             for item in violation['items']))

if __name__ == '__main__':
    rows_path, baseline_report, schematic = map(Path, sys.argv[1:])
    with rows_path.open() as stream:
        rows = list(csv.DictReader(stream))
    prior = set(report_objects(baseline_report))
    source = schematic.read_text()
    markers = []
    for row in rows:
        number = int(row['id'][4:])
        if number not in DECISIONS:
            continue
        x, y = float(row['x_mm']), float(row['y_mm'])
        object_key = (row['sheet_uuid_path'], row['type'], row['severity'],
                      ((row['uuid'], row['kicad_description'], x, y),))
        assert object_key in prior
        assert row['type'] == 'pin_not_connected'
        assert not re.search(rf'\(no_connect\s+\(at {x:g} {y:g}\)', source)
        token = uuid.uuid5(uuid.NAMESPACE_URL, f'dc6f6dd:round4:NC:{row["uuid"]}')
        markers.append(f'\t(no_connect\n\t\t(at {x:g} {y:g})\n\t\t(uuid "{token}")\n\t)\n')
    assert len(markers) == len(DECISIONS)
    assert source.endswith(')\n')
    schematic.write_text(source[:-2] + ''.join(markers) + ')\n')
