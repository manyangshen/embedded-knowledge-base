#!/usr/bin/env python3
"""Verify the inventory against KiCad reports and emit one disposition per error."""

import argparse
import collections
import csv
import json
from pathlib import Path
import xml.etree.ElementTree as ET


CLOSED = {
    "ERC-130": {
        "decision": "冻结的 5 V VDD_IN 方案不需要 MODULE_ID 宽压判别",
        "basis": "DG §6.1 Module ID 将载板上拉要求限定为需支持扩展 VDD_IN 范围的载板。V5 第 15 行选用由 12 V 输入转换的 5 V SoM 轨。J15.217 是无外部成员的单端点。",
        "source": "DG v1.5 pp.16、18 表 6-1、§6.1 Module ID；V5:13–15；网表对照",
        "implementation": "候选原理图 J15.217 (104.14, 133.35) mm 加 NC；网表仅该端点新增 +no_connect。若以后启用宽压，重审 MODULE_ID 检测和切换电路。",
    },
}


def read_report(path):
    data = json.loads(path.read_text())
    return {key: value for key, value in data.items() if key != "date"}


def violations(report):
    for sheet in report["sheets"]:
        for entry in sheet["violations"]:
            item, = entry["items"]
            yield (
                sheet["uuid_path"], entry["type"], entry["severity"], item["uuid"],
                item["description"], item["pos"]["x"], item["pos"]["y"],
            )


def row_key(row):
    return (
        row["sheet_uuid_path"], row["type"], row["severity"], row["uuid"],
        row["kicad_description"], float(row["x_mm"]), float(row["y_mm"]),
    )


def by_id(path):
    decisions = {}
    with path.open(encoding="utf-8", newline="") as stream:
        for rule in csv.DictReader(stream, delimiter="\t"):
            for span in rule["ids"].split(","):
                first, sep, last = span.partition("-")
                for number in range(int(first), int(last if sep else first) + 1):
                    record = f"ERC-{number:03d}"
                    assert record not in decisions, record
                    decisions[record] = {key: value for key, value in rule.items() if key != "ids"}
    return decisions


def export_dispositions(r2, report_dir, source_dir):
    before = read_report(report_dir / "before/erc.json")
    after = read_report(report_dir / "after/erc.json")
    assert before == read_report(r2 / "candidate/erc.json")
    assert collections.Counter(violations(after)) <= collections.Counter(violations(before))
    assert before["ignored_checks"] == after["ignored_checks"]
    before_items = collections.Counter(violations(before))
    after_items = collections.Counter(violations(after))
    with (r2 / "erc-items.csv").open(encoding="utf-8", newline="") as stream:
        rows = [row for row in csv.DictReader(stream) if row["disposition"] == "未关闭"]
    assert len(rows) == len({row["id"] for row in rows}) == before_items.total() == 135
    assert collections.Counter(map(row_key, rows)) == before_items
    decisions = by_id(source_dir / "decision-basis.tsv")
    assert set(decisions).isdisjoint(CLOSED)
    assert {row["id"] for row in rows} == set(decisions) | CLOSED.keys()
    assert before_items - after_items == collections.Counter(
        row_key(row) for row in rows if row["id"] in CLOSED
    )

    with (report_dir / "erc-items.csv").open("w", encoding="utf-8", newline="") as stream:
        fields = [
            "id", "type", "severity", "ref", "pin", "function", "uuid", "x_mm", "y_mm", "sheet_uuid_path",
            "kicad_description", "disposition", "after_erc", "decision", "basis", "source", "implementation",
            "option_a", "consequence_a", "option_b", "consequence_b",
        ]
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            record = row["id"]
            output = {key: value for key, value in row.items() if key in fields}
            if record in CLOSED:
                output.update(disposition="关闭", after_erc="消失", **CLOSED[record])
            else:
                assert all(decisions[record].values())
                output.update(disposition="需产品决策", after_erc="仍为 error", **decisions[record])
            writer.writerow(output)
    return {
        "before_erc": dict(collections.Counter(item[1] for item in before_items.elements())),
        "after_erc": dict(collections.Counter(item[1] for item in after_items.elements())),
        "closed": sorted(CLOSED),
        "waived": 0,
        "product_decision_count": len(decisions),
        "new_diagnostics": 0,
        "conditional_nc": ["ERC-126", "ERC-128", "ERC-156"],
        "erc_ignored_checks": [check["key"] for check in after["ignored_checks"]],
    }


def nets(path):
    root = ET.parse(path)
    return {
        net.attrib["name"]: {
            (node.attrib["ref"], node.attrib["pin"]): node.attrib["pintype"] for node in net.findall("node")
        }
        for net in root.findall("./nets/net")
    }


def compare_netlists(work_dir):
    before = nets(work_dir / "before.xml")
    after = nets(work_dir / "after.xml")
    assert len(before) == len(after) == 220 and before.keys() == after.keys()
    assert all(before[name].keys() == after[name].keys() for name in before)
    changes = [
        (name, pin, before[name][pin], after[name][pin])
        for name in before for pin in before[name] if before[name][pin] != after[name][pin]
    ]
    name, pin, old_type, new_type = changes[0]
    assert len(changes) == 1 and pin == ("J15", "217") and len(after[name]) == 1
    assert (old_type, new_type) == ("passive", "passive+no_connect")
    expected_group_sizes = {("J15", "252"): 10, ("J2", "12"): 9, ("J2", "1"): 82, ("J2", "68"): 1}
    verified_groups = {}
    for pin, expected in expected_group_sizes.items():
        net_name, = (name for name, members in after.items() if pin in members)
        assert len(after[net_name]) == expected, (pin, net_name, len(after[net_name]))
        verified_groups[".".join(pin)] = {"net": net_name, "endpoints": expected}
    return {
        "nets_with_identical_names_and_endpoints": len(before),
        "single_endpoint_with_nc_type_change": changes,
        "verified_decision_net_groups": verified_groups,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("round2", type=Path)
    parser.add_argument("report_dir", type=Path)
    parser.add_argument("work_dir", type=Path)
    args = parser.parse_args()
    result = export_dispositions(args.round2, args.report_dir, Path(__file__).resolve().parent)
    result["netlist"] = compare_netlists(args.work_dir)
    for phase in ("before", "after"):
        drc = read_report(args.report_dir / phase / "drc.json")
        assert drc == read_report(args.round2 / "candidate/drc.json")
        result[f"{phase}_drc"] = {
            key: len(drc[key]) for key in ("violations", "unconnected_items", "schematic_parity", "ignored_checks")
        }
    (args.report_dir / "verification.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
