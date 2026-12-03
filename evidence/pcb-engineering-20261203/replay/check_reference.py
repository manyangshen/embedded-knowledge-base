#!/usr/bin/env python3
"""Check the reference copper under the straight CLK_DEMO trace in these fixtures."""
import argparse
import json
import math
from pathlib import Path
import sys

try:
    import pcbnew
except ImportError:
    print("需要带 KiCad 10 pcbnew 绑定的 Python。在本试验的 Linux 环境中使用 /usr/bin/python3。", file=sys.stderr)
    sys.exit(2)


def check(path, config):
    b = pcbnew.LoadBoard(str(path))
    if b.GetCopperLayerCount() != config["copper_layers"]:
        raise ValueError("铜层数与规则适用条件不匹配")
    if (config["signal_layer"], config["reference_layer"]) != ("F.Cu", "In1.Cu"):
        raise ValueError("本几何检查仅支持顶层水平直线和紧邻的 In1.Cu")
    signal = [t for t in b.GetTracks() if t.GetNetname() == config["signal_net"]]
    if len(signal) != 1 or type(signal[0]) is not pcbnew.PCB_TRACK:
        raise ValueError("被测网络必须是单段直线。分支、换层或圆弧需要其他检查")
    track = signal[0]
    a, z = track.GetStart(), track.GetEnd()
    if track.GetLayer() != pcbnew.F_Cu or a.y != z.y:
        raise ValueError("本试件的走线应为 F.Cu 上的水平直线")
    refs = [zone for zone in b.Zones()
            if not zone.GetIsRuleArea() and zone.IsOnLayer(pcbnew.In1_Cu)
            and zone.GetNetname() == config["reference_net"]
            and zone.GetZoneName() == config["zone_name"]]
    if len(refs) != 1:
        raise ValueError("需要规则指定的唯一 In1.Cu 参考覆铜")

    # Exclude the two connector launches, including pad antipads, from this local test.
    left, right = sorted([a.x, z.x])
    margin_mm = config["pad_end_exclusion_mm"]
    if not math.isfinite(margin_mm) or margin_mm < 0:
        raise ValueError("焊盘端排除长度须为有限非负值")
    margin = pcbnew.FromMM(margin_mm)
    left += margin
    right -= margin
    if left >= right or track.GetWidth() <= 0:
        raise ValueError("走线内部检查区域为空")
    y1 = a.y - track.GetWidth() // 2
    y2 = y1 + track.GetWidth()
    strip = pcbnew.SHAPE_POLY_SET()
    strip.NewOutline()
    for x, y in [(left, y1), (right, y1), (right, y2), (left, y2)]:
        strip.Append(x, y)
    # Recalculate the actual fill. A zone boundary alone does not describe its copper.
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    copper = refs[0].GetFilledPolysList(pcbnew.In1_Cu)
    strip.BooleanSubtract(copper)
    mm = pcbnew.FromMM(1)
    area = strip.Area() / (mm * mm)
    if area == 0:
        print("PASS 受检走线投影全部有参考铜，缺铜面积 0 mm²")
        return 0
    box = strip.BBox()
    print(f"FAIL 受检走线投影缺铜 {area:.3f} mm²，"
          f"缺铜范围 x={box.GetLeft()/mm:.3f}…{box.GetRight()/mm:.3f} mm")
    return 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("board", type=Path)
    parser.add_argument("--rule", type=Path, default=Path(__file__).resolve().with_name("rule.json"))
    args = parser.parse_args()
    path = args.board
    if not path.is_file():
        parser.error(f"找不到板文件 {path}")
    try:
        config = json.loads(args.rule.read_text(encoding="utf-8"))["project"]
        return check(path, config)
    except (ValueError, OSError, KeyError, TypeError, RuntimeError) as error:
        print(f"当前输入无法按本试件判定：{error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

