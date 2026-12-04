"""Audit the baseline and rerun ERC reports and list all baseline dispositions."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import re
import uuid

PIN = re.compile(r"^Symbol (\S+) (?:Hidden pin|Pin) (\S+) \[(.*?), ")
NC_J15 = {
    **dict.fromkeys((89, 91, 93, 95, 97, 104, 106, 108, 110, 112), "SPI"),
    **dict.fromkeys((193, 195, 197, 199, 220, 222, 224, 226), "I²S"),
    **dict.fromkeys((94, 96), "显示控制"),
    **dict.fromkeys((114, 116, 120, 122), "摄像头控制/时钟"),
    **dict.fromkeys((182, 183), "PCIe1 边带"),
}
NC_J2 = {40: "SMBus 时钟", 42: "SMBus 数据"}
NC_SOURCE_J15 = "DG-10931-001 v1.5 表 14-1；产品 1788fa5:requirements/v5-frozen-design-input.md:5-7"
NC_SOURCE_J2 = "SP-11324-001 v1.3 表 2-7，J11.40/42；产品 1788fa5:requirements/v5-frozen-design-input.md:5-7"
POWER_SOURCE = "DG-10931-001 v1.5 §6.1；产品 1788fa5:requirements/v5-frozen-design-input.md:13-15"
PRODUCT_OPEN = "产品 1788fa5:evidence/step3-next-batch-20261203/README.md:14-21"


def violations(path):
    report = json.loads(path.read_text())
    return [
        (sheet["uuid_path"], item)
        for sheet in report["sheets"]
        for item in sheet["violations"]
    ]


def item_key(sheet, item):
    return sheet, item["type"], tuple(sorted(obj["uuid"] for obj in item["items"]))


def severity(item):
    return "exclusion" if item.get("excluded") else item["severity"]


def parse_pin(item):
    match = PIN.match(item["items"][0]["description"])
    if not match:
        raise ValueError(f"Unexpected ERC object: {item}")
    ref, pin, function = match.groups()
    return ref, int(pin), function


def no_connect_reason(ref, pin):
    if ref == "J15" and pin in NC_J15:
        return f"冻结快照未分配该{NC_J15[pin]}接口；指南允许未用引脚悬空", NC_SOURCE_J15
    if ref == "J2" and pin in NC_J2:
        return f"本候选采用原生 PCIe/NVMe，未分配{NC_J2[pin]}；开发板 x4 对应脚同样未使用；选定 SSD 时复核", NC_SOURCE_J2
    return None


def open_reason(ref, pin, function, kind):
    if kind == "power_pin_not_driven":
        return "GND 已共网，现有设计缺实际载板电源回路；保留待实现电源源端", POWER_SOURCE
    if ref == "J2":
        return {
            12: ("同网九个 3.3 V 焊盘，缺实际 3.3 V 供电与去耦", POWER_SOURCE),
            68: ("待 SSD 选型确定 SUSCLK 要求及实际驱动源", "SP-11324-001 v1.3 表 2-7；" + PRODUCT_OPEN),
            44: ("待决定 ALERT 的电气连接和固件支持，开发板 x4 使用该脚", "SP-11324-001 v1.3 表 2-7；" + PRODUCT_OPEN),
            10: ("待确定 SSD 活动灯用途、极性及所选器件要求", "SP-11324-001 v1.3 表 2-7；" + PRODUCT_OPEN),
        }[pin]
    if pin in {217, 235, 252, 233, 237, 239, 240, 178, 210}:
        return "供电、时序、模块 ID、睡眠/时钟或 RTC，待结合实际模块和电源电路逐针关闭", "DG-10931-001 v1.5 表 6-1/§6.1；" + POWER_SOURCE
    if pin in {261, 262}:
        return "连接器 MP 焊盘待按正式连接器图和机械/接地方案定案", PRODUCT_OPEN
    if "USB" in function or pin == 214 or function.startswith(("UART", "~{UART", "GPIO", "Fan", "I2C")):
        return "冻结范围含 USB 调试、UART/GPIO；待确定实际管脚分配、电压域、启动/恢复和复用", PRODUCT_OPEN
    return "接口未实施，待确认实际型号、pinmux 和未用端接。专用 SFIO 按设计检查表逐针核实", "DG-10931-001 v1.5 §14.2；" + PRODUCT_OPEN


def add_nc(baseline, schematic, output):
    text = schematic.read_text()
    assert text.rstrip().endswith(")")
    points = {}
    for _, item in baseline:
        if item["type"] != "pin_not_connected":
            continue
        ref, pin, _ = parse_pin(item)
        if no_connect_reason(ref, pin):
            pos = item["items"][0]["pos"]
            points[(ref, pin)] = (pos["x"], pos["y"])
    expected = {("J15", pin) for pin in NC_J15} | {("J2", pin) for pin in NC_J2}
    assert points.keys() == expected
    assert len(set(points.values())) == len(points)
    markers = []
    for (ref, pin), (x, y) in sorted(points.items()):
        marker = uuid.uuid5(uuid.NAMESPACE_URL, f"carrier-1788fa5/round2/NC/{ref}/{pin}")
        markers.append(f'\t(no_connect (at {x:.4f} {y:.4f}) (uuid "{marker}"))\n')
    output.write_text(text.rstrip()[:-1] + "".join(markers) + ")\n")


def inventory(baseline, candidate, output_dir):
    remaining = Counter(item_key(sheet, item) for sheet, item in candidate)
    groups = {}
    rows = []
    for sheet, item in sorted(baseline, key=lambda row: (row[1]["type"], severity(row[1]), parse_pin(row[1])[:2])):
        kind, level = item["type"], severity(item)
        ref, pin, function = parse_pin(item)
        key = item_key(sheet, item)
        nc = no_connect_reason(ref, pin)
        if remaining[key]:
            remaining[key] -= 1
            assert not nc, f"NC fix failed for {ref}.{pin} ({kind})"
            status = "未关闭"
            reason, source = open_reason(ref, pin, function, kind)
        else:
            assert nc, f"Unexpected removal for {ref}.{pin} ({kind})"
            status = "已修复（明确 NC）"
            reason, source = nc
        groups.setdefault((kind, level), Counter())[status] += 1
        obj = item["items"][0]
        rows.append([f"ERC-{len(rows)+1:03}", kind, level, ref, pin, function, obj["uuid"],
                     obj["pos"]["x"], obj["pos"]["y"], sheet, obj["description"], status, reason, source])
    assert not +remaining, f"New ERC items: {+remaining}"
    with (output_dir / "erc-items.csv").open("w", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["id", "type", "severity", "ref", "pin", "function", "uuid", "x_mm", "y_mm",
                         "sheet_uuid_path", "kicad_description", "disposition", "basis", "source"])
        writer.writerows(rows)
    summary = [
        {"type": kind, "severity": level, "baseline": sum(counts.values()),
         "fixed": counts["已修复（明确 NC）"], "remaining": counts["未关闭"], "waived": 0}
        for (kind, level), counts in groups.items()
    ]
    (output_dir / "erc-groups.json").write_text(json.dumps(summary, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    nc = commands.add_parser("add-nc")
    for arg in ("baseline", "schematic", "output"):
        nc.add_argument(arg, type=Path)
    group = commands.add_parser("inventory")
    for arg in ("baseline", "candidate", "output_dir"):
        group.add_argument(arg, type=Path)
    args = parser.parse_args()
    baseline = violations(args.baseline)
    if args.command == "add-nc":
        add_nc(baseline, args.schematic, args.output)
    else:
        inventory(baseline, violations(args.candidate), args.output_dir)


if __name__ == "__main__":
    main()
