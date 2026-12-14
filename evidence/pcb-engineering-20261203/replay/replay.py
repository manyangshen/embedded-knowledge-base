#!/usr/bin/env python3
"""Replay the two boards and two independently varied controls with KiCad 10."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

try:
    import pcbnew as p
except ImportError:
    print("请使用安装了 KiCad 10 pcbnew 绑定的 Python 运行。", file=sys.stderr)
    sys.exit(2)

HERE = Path(__file__).resolve().parent


def add_controls(work):
    source = work / "continuous.kicad_pcb"
    cut = p.LoadBoard(str(source))
    trace = next(t for t in cut.GetTracks() if t.GetNetname() == "CLK_DEMO")
    trace.SetEnd(p.VECTOR2I(p.FromMM(40), p.FromMM(15)))
    p.SaveBoard(str(work / "disconnected.kicad_pcb"), cut)

    off = p.LoadBoard(str(source))
    zone = next(z for z in off.Zones() if z.GetZoneName() == "GND_REF")
    poly = zone.Outline()
    h = poly.NewHole(0)
    for x, y in [(28, 17), (28, 28), (32, 28), (32, 17)]:
        poly.Append(p.VECTOR2I(p.FromMM(x), p.FromMM(y)), 0, h)
    p.ZONE_FILLER(off).Fill(off.Zones())
    p.SaveBoard(str(work / "off-trace-void.kicad_pcb"), off)
    for stem in ("disconnected", "off-trace-void"):
        shutil.copyfile(work / "continuous.kicad_pro", work / (stem + ".kicad_pro"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reports", type=Path, help="保存各次 JSON 和专用检查输出的目录")
    args = parser.parse_args()
    cli = shutil.which("kicad-cli")
    if cli is None:
        parser.error("无法找到 kicad-cli")
    with tempfile.TemporaryDirectory(prefix="pcb-return-") as td:
        work = Path(td)
        report = args.reports.resolve() if args.reports else work / "reports"
        report.mkdir(parents=True, exist_ok=True)
        for name in ("continuous.kicad_pcb", "plane-void.kicad_pcb", "continuous.kicad_pro",
                     "plane-void.kicad_pro", "fp-lib-table"):
            shutil.copyfile(HERE / name, work / name)
        add_controls(work)
        passed = True
        cases = [("continuous", 0, 0), ("plane-void", 0, 1),
                 ("off-trace-void", 0, 0), ("disconnected", 5, 0)]
        for stem, expected_drc, expected_geometry in cases:
            board = work / (stem + ".kicad_pcb")
            drc = subprocess.run([cli, "pcb", "drc", "--refill-zones", "--severity-all",
                                  "--exit-code-violations", "--format", "json", "-o",
                                  str(report / (stem + ".drc.json")), str(board)],
                                 text=True, capture_output=True)
            local = subprocess.run([sys.executable, str(HERE / "check_reference.py"), str(board)],
                                   text=True, capture_output=True)
            output = local.stdout + local.stderr
            (report / (stem + ".geometry.txt")).write_text(output, encoding="utf-8")
            print(f"{stem:<16} DRC={drc.returncode}  REF={local.returncode}  {output.strip()}")
            if (drc.returncode, local.returncode) != (expected_drc, expected_geometry):
                passed = False
                print(drc.stdout + drc.stderr, file=sys.stderr)
        return 0 if passed else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, RuntimeError, StopIteration, ValueError) as error:
        print(f"试件或环境不完整：{error}", file=sys.stderr)
        sys.exit(2)

