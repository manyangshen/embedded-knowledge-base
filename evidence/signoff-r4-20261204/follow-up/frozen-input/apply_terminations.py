"""Apply the documented terminations to the 90-item intermediate candidate."""
import csv
from pathlib import Path
import sys
import uuid

prior, schematic, output = map(Path, sys.argv[1:])
rules = {
    160: ('PCI-SIG PCI Express M.2 r4.0 v1.0 §3.3 表 3-26、表 3-29、§5.2 表 5-8；SP-11324-001 v1.3 表 2-7',
          '最小 NVMe 仅 PCIe 带内操作，省略可选 SMBus 管理及 ALERT#；SSD 选型时复核可无带外管理运行。'),
    **dict.fromkeys(range(1, 25), ("Disp_Cam 43–44", "未用 CSI 时钟和数据腿按极性成对 NC")),
    **dict.fromkeys(
        [25, 26, 27, 28, 29, 30, 31, 32, 33, 35, 37, 38, 39, 40,
         42, 44, 88, 89, 90, 92],
        ("USB_PEX 43–44", "仅使用 PCIe0/C4 x4 和 USB0 USB 2.0，未用高速收发腿 NC"),
    ),
    **dict.fromkeys([34, 36, 95, 97], ("USB_PEX 45", "未用 PCIe 参考时钟两腿 NC")),
    **dict.fromkeys(
        [41, 43, 45, 46, 47, 48, 49, 50, 59, 61],
        ("Disp_Cam 38–39", "最小版省略显示，未用 DP 主链路和 AUX 差分腿 NC"),
    ),
    **dict.fromkeys([73, 75, 78, 80], ("USB_PEX 42", "最小版仅用 USB0，未用 USB1/2 两腿均 NC")),
    **dict.fromkeys(
        [101, 103, 105, 107, 109, 111, 113, 115, 117, 119],
        ("Ethernet 16–17", "最小版省略以太网，未用 MDI 和 LED NC"),
    ),
    **dict.fromkeys(
        [122, 143],
        ("DG-10931-001 v1.5 §13.1、§14.1 表 14-1", "最小外部接口不分配 PWM/TACH 或 GPIO 复用；散热器与温度验收独立开放"),
    ),
}
with prior.open() as stream:
    rows = list(csv.DictReader(stream))

source = schematic.read_text()
markers = []
for row in rows:
    index = int(row["id"].removeprefix("ERC-"))
    rule = rules.get(index)
    if rule:
        assert row["followup_disposition"] == "开放" and row["type"] == "pin_not_connected"
        point = f'{float(row["x_mm"]):g} {float(row["y_mm"]):g}'
        key = uuid.uuid5(uuid.NAMESPACE_URL, f'r4-frozen-termination:{row["uuid"]}')
        markers.append(f'\t(no_connect (at {point}) (uuid "{key}"))\n')
        row["frozen_disposition"] = "关闭"
        row["frozen_source"], row["frozen_basis"] = rule
        row["frozen_implementation"] = "原理图 NC"
    else:
        row["frozen_disposition"] = row["followup_disposition"]
        row["frozen_source"] = row["followup_source"]
        row["frozen_basis"] = row["followup_basis"] if row["followup_disposition"] == "关闭" else row["required_decision_or_work"]
        row["frozen_implementation"] = row["followup_implementation"]

assert len(markers) == len(rules)
assert source.endswith(")\n")
schematic.write_text(source[:-2] + "".join(markers) + ")\n")
with output.open("w") as stream:
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
