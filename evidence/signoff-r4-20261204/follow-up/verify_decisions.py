"""Reconcile the 118 archived ERC objects, current ERC results, and KiCad XML nets."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
from xml.etree import ElementTree

DG = "NVIDIA DG-10931-001 v1.5"
V5 = "V5 冻结输入"
V6 = "V6 产品工作契约"
CONCEPT = "NVIDIA P3768-A04 Concept Schematics"
FORUM = "NVIDIA Trumany，论坛 261028"
DECISIONS = {}


def close(ids, source, rationale, implementation="原理图加 NC，保留 PCB 原焊盘。"):
    for number in ids:
        DECISIONS[number] = (source, rationale, implementation)


close((76, 83, 84, 85, 121, 125, 129, 131, 141), f"{DG} 表 2-2、表 14-1；{V5} 接口；{V6} 主线",
      "候选外部 GPIO 最小分配保留 GPIO02/03，省略此脚的 GPIO/时钟/PWM 用途；未用 GPIO 可悬空。变更排针分配时复核。")
close((124,), f"{DG} 表 2-2、表 14-1；{V5} 接口",
      "GPIO09 候选未用于音频或 GPIO 排针，按未用 GPIO 条目悬空。")
close((86, 87), f"{DG} 表 12-9、12-11；SP-11324-001 v1.3 §3.5 表 3-5；{V5} 接口",
      "参考板将 CAN_TX/RX 直接引至选装 J17，表 12-11 仅规定接入 CAN PHY 时的连接。最小候选省略 CAN PHY 和选装接口，两端悬空，BSP 不启用 CAN。")
close((91, 93, 94, 96), f"{DG} 表 7-2、7-3；{FORUM} #1 的第 4 问、#3 的第 4 答；{V5} NVMe",
      "原厂明确答复未用的 167、169、172、174 数据脚可悬空。最小候选仅用 PCIe0/C4 x4。")
close((132, 134, 136, 138), f"{DG} 表 7-2、13-2、14-1；{FORUM} #5；{V5} NVMe",
      "原厂勘误将 §14.1 的 PCIe 编号范围更正为 3:0。该 C7/C9 MPIO 边带已有模块侧 RST 4.7 kΩ 或 CLKREQ 47 kΩ 上拉，未用可悬空。")
close((140, 142), f"{DG} 表 7-2、7-4；{CONCEPT} 第 22 页 M.2 Key-M [B]；{V5} NVMe",
      "227/229 为 C9 参考时钟输出。P3768 默认 C7 x2 配置使用 PCIE2_CLK，C9 时钟仅接到未装的共版选择路径。候选省略 C9 与该选择电路，两腿 NC。")
close((98,), f"{DG} 表 6-1、13-1；{V6} 启停和恢复",
      "候选不采用 SC7 外设门控和睡眠状态灯。MOD_SLEEP* 为 1.8 V 状态输出，表 6-1 的用途是控制睡眠时关闭的外设。电源时序仍由 POWER_EN、SHUTDOWN_REQ*、SYS_RESET* 单独实现。")
close((123,), f"{DG} 表 6-1；{CONCEPT} 第 21 页 M.2 Key-M [A]；{V5} NVMe",
      "模块 1.8 V CLK_32K_OUT 按手册用于需要睡眠/挂起时钟的外设（如 Key E）。候选省略 Key E，x4 Key M 采用独立时钟作为需时钟时的参考方案。J2.68 与 SSD 时钟供电仍开放。")
close((152,), f"{DG} 表 6-1、§6.1.1.2–3；SP-11324-001 v1.3 表 3-4；{V6} 启停",
      "候选选用接电自动启动，省略外部休眠/唤醒键。表 6-1 把该 GPIO 定义为可选，参考板仅用按键在禁用自动上电的模式下触发。主电源控制逻辑仍开放。")
close((154, 155), "TE 2309413-1 Mechanical Attachment / Number of Positions；DG-10931-001 v1.5 §5.1–2；"
      "Antmicro 34f0e7f5fbca441191e20ed55d93cf8614e12bed 的 J15 同料号原理图与 PCB",
      "该料号为 260 位连接器，额外两片为机械 Solder Peg。上游同料号的两片焊脚各为无外连单端点。保留焊接固定，SoM 独立安装柱的接地另实施。")
close((127,), f"{DG} §3.2、表 6-1；SP-11324-001 v1.3 表 3-4 J14.9/10",
      "J15.214 在复位释放时拉低可进入恢复，默认由模块内部上拉保持。参考板以常开短接至地触发；候选用板背常开跳线实现。",
      "原理图与 PCB 补入 JP1；1 脚经 /FORCE_RECOVERY_N 接 J15.214，2 脚经贯通地孔接 /GND。")

OPEN = {
    "CSI 相机配置及专用端接": "候选省略相机。取得 DG §14.2 同版本 Schematic Checklist 中 CSI 的未用时钟和数据腿端接，逐腿实施并禁用相机 pinmux 与 BSP 节点。",
    "USB SuperSpeed 端口和 UPHY": "候选仅用 USB2。取得 DG §14.2 的 USBSS 未用 TX/RX 条目，按表 7-2/7-3 的 UPHY 映射分别批准悬空或实施给定的端接。",
    "PCIe2/3 数据线及 UPHY2": "取得同版本 Checklist 的 C7/C9 未用数据腿规定，按 UPHY2 实际映射成对实施，并选定禁用 C7/C9 的 BSP 配置。",
    "PCIe2/3 参考时钟": "明确 C7 PHY 差分时钟的未用规定。P3768 默认仍使用 C7 CLK；不能从 C9 选择支路直接核销 C7。",
    "PCIe1 PHY 参考时钟": "依据同版本 Checklist 确认 C1 专用 PHY 输出未用规定；论坛对 167/169/172/174 的答复没有覆盖 173/175。",
    "显示端口与 DP1 端接": "取得同版本 Checklist 的 DP1 主链路与 AUX 两类未用规则；候选无显示，须分别核对输出与 AUX，不能从 HPD 的 NC 推及。",
    "USB0 VBUS 或 GPIO00 复用": "批准 USB0 调试/恢复共用的 device-only 接口，按 DG 表 7-1、图 7-1、表 7-8 实现 GPIO00 的 5 V 至 1.8 V VBUS 检测和 BSP；JP1 仅提供恢复触发。",
    "UART0 排针及流控": "按 V6 固定 UART0 TX/RX，实现双向数据的两路 1.8/3.3 V 定向转换、掉电隔离、源端/针序和数据握手。确认受控 1.8 V/3.3 V 供电与 SYS_RESET* 的使能时序。",
    "USB0 主调试/Force Recovery": "确定下边连接器和机箱开孔，实现 DG 图 7-1 的 USB0 device 数据、VBUS 检测、ESD 与表 7-5 差分布线；随后做 recovery 与正常 USB 调试的端到端验收。",
    "USB1/2 分配": "候选把调试及恢复集中到 USB0。取得同版本 Checklist 对不用的 USB2.0 PHY 接脚的端接条目，再关闭这两对及相应 BSP 节点。",
    "GPIO 与 CLK/PWM 复用分配": "GPIO02/03 分配至候选外部排针，须落实方向、针序、1.8/3.3 V 电平转换、失电隔离及 pinmux。GPIO14 保留至风扇/被动散热方案冻结。",
    "Gigabit Ethernet MDI": "按 V2 确认继续省略 GbE；取得针对候选模块 PHY 的 MDI 未用端接条目后成对处理，或批准磁性件和 RJ45 后按 DG §8 实施。",
    "Gigabit Ethernet LED": "与 GbE 用户需求一起确定省略状态灯，取得针对这两个 LED 输出的未用规则，或按图 8-1 完成器件、极性和限流。",
    "风扇 TACH 或 GPIO08": "按 V6 环境目标确认被动/主动散热。若选主动，按表 12-12/图 12-7 设计 1.8 V TACH 与 GPIO14 PWM；若选被动，明确关闭风扇 pinmux。",
    "SHUTDOWN_REQ* 响应": "实现 §6.1 关机请求与 POWER_EN 撤销，包括断电时电源保持和故障拉低；确认主管、逻辑阈值、延时和恢复策略。",
    "POWER_EN 上电控制": "固定上电主管与电源良好门限，5 V 稳定并完成去耦充电后才使能，接通 SHUTDOWN_REQ* 故障路径。",
    "SYS_RESET* 与时序": "接入外设受控电源使能和规定的放电，并审查双向 1.8 V 开漏隔离、禁止反灌；不能把恢复跳线当成复位时序。",
    "5 V SoM 电源 VDD_IN": "固定 12 V 输入保护、5 V 电源及主管 BOM，接到 10 个 VDD_IN 端点网并复核满载、去耦、上电顺序。",
    "SSD 3.3 V 电源": "确定 SSD 峰值/浪涌后完成受控 3.3 V 电源、负载开关、放电及九个供电脚，供电源输出纳入 ERC。",
    "SSD 管理 ALERT": "按 SSD 料号确定 44 脚的能力和是否需要带外管理。若需要，审查 P3768 第 22 页开漏缓冲及 1.8 V 端接并分配模块输入；否则取得 SSD 明示的 NC 依据。",
    "SSD SUSCLK 两条诊断": "冻结 SSD 料号和低功耗策略。若要求 32.768 kHz，按 P3768 第 21 页所示独立时钟拓扑实施并以 SSD 手册确认幅度/时序；原厂只允许确实不用 SUSCLK 的 SSD 将 68 脚 NC。",
    "真实地回路与电源标志": "将 12 V 电源连接器回路、两路稳压器和系统地实际接入 /GND；核实真实来源后用 PWR_FLAG 表达外部源，或由实际电源输出符号表达。",
}


def objects(report):
    return {
        (sheet["uuid_path"], violation["type"], violation["severity"],
         tuple((item["uuid"], item["description"], item["pos"]["x"], item["pos"]["y"])
               for item in violation["items"]))
        for sheet in report["sheets"] for violation in sheet["violations"]
    }


def key(row):
    return (row["sheet_uuid_path"], row["type"], row["severity"],
            ((row["uuid"], row["kicad_description"], float(row["x_mm"]), float(row["y_mm"])),))


def netlist(path):
    nets = ElementTree.parse(path).findall("./nets/net")
    pins = {}
    for net in nets:
        for node in net.findall("node"):
            ident = (node.get("ref"), node.get("pin"))
            assert ident not in pins
            pins[ident] = (net.get("name"), node.get("pinfunction"), node.get("pintype"))
    return len(nets), pins


def verify(prior_csv, before, after, before_xml, after_xml, output_csv):
    with prior_csv.open() as stream:
        rows = [row for row in csv.DictReader(stream) if row["round4_disposition"] == "开放"]
    old, new = (json.loads(path.read_text()) for path in (before, after))
    before_keys, after_keys = objects(old), objects(new)
    assert len(rows) == len(before_keys) == 118
    assert {key(row) for row in rows} == before_keys
    assert old["ignored_checks"] == new["ignored_checks"]
    assert old["included_severities"] == new["included_severities"]
    assert not after_keys - before_keys

    n_before, pins_before = netlist(before_xml)
    n_after, pins_after = netlist(after_xml)
    new_pins = set(pins_after) - set(pins_before)
    assert new_pins == {("JP1", "1"), ("JP1", "2")}
    assert len(pins_after) == len(pins_before) + 2
    assert pins_after["JP1", "1"][0] == "/FORCE_RECOVERY_N" and pins_after["JP1", "2"][0] == "/GND"
    nc_pins = set()
    with output_csv.open("w", newline="") as stream:
        csv_out = csv.DictWriter(stream, list(rows[0]) + [
            "followup_disposition", "followup_source", "followup_basis",
            "followup_implementation", "required_decision_or_work", "followup_erc",
        ])
        csv_out.writeheader()
        for row in rows:
            decision = DECISIONS.get(int(row["id"][4:]))
            if decision:
                assert key(row) not in after_keys
                row.update(followup_disposition="关闭", followup_source=decision[0], followup_basis=decision[1],
                           followup_implementation=decision[2], followup_erc="原对象诊断消失")
                if row["id"] != "ERC-127":
                    nc_pins.add((row["ref"], row["pin"]))
            else:
                assert key(row) in after_keys
                row.update(followup_disposition="开放", followup_source=row["round4_basis_source"],
                           followup_basis=row["remaining_reason"],
                           required_decision_or_work=OPEN[row["round4_basis"]], followup_erc="原对象仍报 error")
            csv_out.writerow(row)

    for pin, (net, function, pintype) in pins_before.items():
        expected = (net, function, pintype)
        if pin in nc_pins:
            assert sum(item[0] == net for item in pins_before.values()) == 1
            expected = (net, function, pintype + "+no_connect")
        elif pin == ("J15", "214"):
            assert sum(item[0] == net for item in pins_before.values()) == 1
            expected = ("/FORCE_RECOVERY_N", function, pintype)
        assert pins_after[pin] == expected, pin
    assert n_before == n_after

    return {
        "before": dict(Counter(key[1] for key in before_keys)),
        "after": dict(Counter(key[1] for key in after_keys)),
        "closed": len(before_keys - after_keys), "waived": 0, "open": len(after_keys), "new": 0,
        "ignored_checks": new["ignored_checks"],
        "netlist": {"net_count": [n_before, n_after], "pin_members": [len(pins_before), len(pins_after)],
                    "nc_markers": len(nc_pins), "reconnected_pins": ["J15.214"],
                    "new_pins": ["JP1.1", "JP1.2"], "unchanged_existing_pin_members": len(pins_before) - len(nc_pins) - 1},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("prior_csv", "before", "after", "before_xml", "after_xml", "output_csv"):
        parser.add_argument(name, type=Path)
    print(json.dumps(verify(**vars(parser.parse_args())), indent=2, ensure_ascii=False))
