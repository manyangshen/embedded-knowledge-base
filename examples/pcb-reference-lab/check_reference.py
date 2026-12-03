#!/usr/bin/env python3
"""Check reference copper under a collinear horizontal trace chain."""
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
    if not signal or any(type(t) is not pcbnew.PCB_TRACK for t in signal):
        raise ValueError("网络须仅包含直线段；过孔或圆弧不支持")
    pads = [pad for fp in b.GetFootprints() for pad in fp.Pads()
            if pad.GetNetname() == config["signal_net"]]
    if len(pads) > 2:
        raise ValueError("网络包含多于两个焊盘，无法排除分支")
    width = signal[0].GetWidth()
    y = signal[0].GetStart().y
    intervals = []
    for track in signal:
        a, z = track.GetStart(), track.GetEnd()
        if (track.GetLayer() != pcbnew.F_Cu or a.y != y or z.y != y
                or track.GetWidth() != width or width <= 0 or a.x == z.x):
            raise ValueError("仅支持同层、等宽、共线的水平直线段")
        intervals.append(tuple(sorted((a.x, z.x))))
    intervals.sort()
    # Strict endpoint equality rules out gaps, duplicate/overlapping segments,
    # branches and ambiguous topology. Never interpolate missing copper.
    if any(prev[1] != cur[0] for prev, cur in zip(intervals, intervals[1:])):
        raise ValueError("线段必须无重叠且首尾相接；断线或其他拓扑无法判定")
    refs = [zone for zone in b.Zones()
            if not zone.GetIsRuleArea() and zone.IsOnLayer(pcbnew.In1_Cu)
            and zone.GetNetname() == config["reference_net"]
            and zone.GetZoneName() == config["zone_name"]]
    if len(refs) != 1:
        raise ValueError("需要规则指定的唯一 In1.Cu 参考覆铜")

    # Exclude the two connector launches, including pad antipads, from this local test.
    left, right = intervals[0][0], intervals[-1][1]
    margin_mm = config["pad_end_exclusion_mm"]
    if not math.isfinite(margin_mm) or margin_mm < 0:
        raise ValueError("焊盘端排除长度须为有限非负值")
    margin = pcbnew.FromMM(margin_mm)
    left += margin
    right -= margin
    if left >= right or width <= 0:
        raise ValueError("走线内部检查区域为空")
    y1 = y - width // 2
    y2 = y1 + width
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
