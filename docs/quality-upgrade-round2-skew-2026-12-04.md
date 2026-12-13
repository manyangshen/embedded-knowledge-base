# 第二轮质量升级 · J2 PCIe RX0 对内偏斜

| 记录项 | 值 |
| --- | --- |
| 请求模型 | `gpt-6.2-sol` |
| 请求推理档 | `high`（跨文件） |
| 输入提交 | `877235a`（`877235a7527905a263704bf57cbe464db4163eca`） |
| 产物路径 | `docs/quality-upgrade-round2-skew-2026-12-04.md`、`docs/deep/pcb-channel-change-review.md`、`evidence/j2-pcie-r1-20261204/check_j2.py`、`evidence/j2-pcie-r1-20261204/README.md` |
| 日期 | 2026-12-04（按请求记录，检索与复跑于 2026-12-03 UTC） |

J2 的冻结设计为 **PCIe Gen3 x4**。载板数据差分对的对内偏斜上限为 **0.15 mm**。原始 PCB 的 RX0 复跑值为 **1.664115 mm**，超限 **1.514115 mm**，脚本退出 **1**。

## 链路配置与检索范围

| 检索位置 | 核对结果 |
| --- | --- |
| 知识库 `877235a` 的 `sources/` 全目录 | 检索 PCIe、PCI Express、Jetson、intra-pair、skew、偏斜、等长，均无命中。 |
| 知识库 PCIe 条目与工程记录 | [通道追踪检查单第 7–17 行](deep/pcb-channel-change-review.md)要求逐网追踪与度量偏斜。[高速接口端点审计第 3–15 行](pcb-endpoint-and-reference-scope.md)提供端点、参考铜及规则核查方法。[首轮记录](../evidence/j2-pcie-r1-20261204/README.md)记载了原板测量值与项目规则缺口。[上游 PCIe 规则第 106–125 行](../evidence/pcb-engineering-20261203/j2/jetson-orin-baseboard.kicad_dru#L106)的 `diff_pair_uncoupled (max 2mm)` 是未耦合长度注释。 |
| `/data/home/pcb-carrier/`，产品提交 `1788fa55d97664eec6176f79e6aa9ae866259cd1` | 检索 `requirements/`、`product/`、`product-preliminary/`、`evidence/` 和上游参考工程的文档与 KiCad 规则。`requirements/v5-frozen-design-input.md` 第 5–6 行指定 **Jetson Orin Nano 8GB P3767** 及“**M.2 2280 Key M，PCIe Gen3 x4**”。第 3 行说明 v5 取代冲突的旧输入，`requirements/v6-product-contract.md` 第 3 行沿用 v5 硬件配置。 |
| 产品端点与板级规则 | `evidence/step3-pcie-source-audit-20261203/README.md` 第 7–9 行以开发板规格 SP-11324-001 表 2-7 核对四通道，`evidence/step3-controls-rules-20261203/README.md` 第 5–9 行记录 PCIe0 Root Port。原始 PCB 的 J2 焊盘确认 RX0–3、TX0–3 和 REFCLK 的映射。`carrier-clean-sheet.kicad_dru` 第 1–6 行只有板边与焊盘净距规则，`carrier-clean-sheet.kicad_pro` 第 120 行是偏斜诊断严重度，第 219–226 行是调线几何参数。两者均没有偏斜上限。 [原始 PCB 的 J2 焊盘与网络（源码第 27 行）](../evidence/j2-pcie-r1-20261204/README.md) |
| NVIDIA 原厂资料 | 模块指南 §3.1 印刷第 9 页确认 NVMe 可经 PCIe0 x4（C4、UPHY0 lanes 7–4）连接。§7.2.1 表 7-10 给出 Gen3/Gen4 载板布线要求。Jetson Linux r36.3 的 PCIe Controller Features 确认 Orin Nano 支持至 Gen3、C4 支持 x4。核对使用 NVIDIA 官方 PDF 的索引正文和原厂 HTML。 [模块设计指南](https://developer.nvidia.com/downloads/jetson-orin-nx-series-nano-series-design-guide) · [Jetson Linux r36.3](https://docs.nvidia.com/jetson/archives/r36.3/DeveloperGuide/HR/JetsonModuleAdaptationAndBringUp/JetsonOrinNxNanoSeries.html#pcie-controller-features) |

## 限值原文与检查口径

NVIDIA `Jetson-Orin-NX-Nano-Design-Guide_DG-10931-001_v1.5.pdf`，§7.2.1 *PCIe Routing Guidelines*，表 7-10，印刷第 38–39 页（PDF 第 48–49 页）。第 39 页的要求列原文如下。 [NVIDIA 模块设计指南](https://developer.nvidia.com/downloads/jetson-orin-nx-series-nano-series-design-guide)

> PCB within pair (intra-pair) skew | 0.15 (1) | mm (ps) | Do trace length (delay) matching before hitting discontinuities.
>
> Within pair (intra-pair) matching between subsequent discontinuities | 0.15 (1) | mm (ps)

脚本对同一 RX0 的两条直连路径应用 **≤ 0.15 mm** 的几何检查。P 腿由 **J15.133 至 J2.43**，N 腿由 **J15.131 至 J2.41**。比较值为两条从焊盘中心到焊盘中心的平面线段中心线总长之差的绝对值，按现有输出精度取至 0.000001 mm。两腿的过孔垂直跨度均为 1.565000 mm，计入该跨度时差值相同。器件封装、过孔存根、传播时延和不连续点之间的分段匹配均超出本次几何检查范围。设备树、实际链路协商及实板性能未验证。

## 改动文件

| 文件 | 改动 |
| --- | --- |
| [check_j2.py](../evidence/j2-pcie-r1-20261204/check_j2.py) | 输出限值、来源和比较字段。任一腿无完整单路径时标记 `not_measurable`，既有端点检查报错。可测偏斜大于 0.15 mm 时新增 `rx0_intra_pair_skew` 违规，`check` 退出 1。 |
| [USB / PCIe 通道追踪条目](deep/pcb-channel-change-review.md#jetson-orin-nano-载板-j2-的-pcie-对内偏斜) | 加入链路配置、限值出处、测量方法和结果。 |
| [首轮证据 README](../evidence/j2-pcie-r1-20261204/README.md) | 链接本记录，首轮复现命令引用 `877235a` 的归档脚本。 |
| 本记录 | 保存检索范围、原文、CAD 输入、命令与复跑结果。 |

## 原始板复跑

在知识库根目录以 Python **3.13.5** 运行。PCB、工程、规则和原理图均逐字节匹配产品提交 `1788fa5`，复跑前后四个源文件的 SHA-256 一致，并与首轮记录相符。原始 PCB SHA-256 为 `5925439af7175d7157183853117303d93822262ad0d08a1a7650ca57b48f99e5`。 [首轮输入散列（源码第 17 行）](../evidence/j2-pcie-r1-20261204/README.md)

```bash
product=/data/home/pcb-carrier/product/jetson-carrier-v1/CLEAN_SHEET_IN_PROGRESS
work=$(mktemp -d /tmp/j2-skew-20261204.XXXXXX)
cp "$product"/carrier-clean-sheet.kicad_{pcb,pro} "$work/"
status=0
python3 evidence/j2-pcie-r1-20261204/check_j2.py check \
  "$work/carrier-clean-sheet.kicad_pcb" > "$work/original.json" || status=$?
printf 'exit=%s\n' "$status"
jq '{planar_skew_abs_mm, with_vias_skew_abs_mm, skew_status, status, violations}' "$work/original.json"
```

```text
exit=1
{
  "planar_skew_abs_mm": 1.664115,
  "with_vias_skew_abs_mm": 1.664115,
  "skew_status": "violation",
  "status": "violation",
  "violations": [
    {
      "rule": "rx0_intra_pair_skew",
      "nets": [
        "/PCIE0_RX0_P",
        "/PCIE0_RX0_N"
      ],
      "planar_skew_abs_mm": 1.664115,
      "maximum_mm": 0.15
    }
  ]
}
```

原始板两腿均连通，平面长度 P 为 56.485576 mm、N 为 58.149691 mm。原始板唯一新增的脚本违规为 RX0 偏斜。另在副本应用首轮线宽补丁，脚本仍退出 1，列出原线宽违规和本次偏斜违规。用临时副本延长 P 腿后，0.149999 mm 退出 0，0.150001 mm 退出 1。删除同一 P 腿线段的临时副本显示 `not_measurable`，因端点图违规退出 1。

按首轮 README 完整复跑。`877235a` 的归档脚本对原始板退出 0、对线宽候选退出 1，两份 JSON 逐字节匹配首轮归档。KiCad DRC 仍为原始板 0 项几何违规、候选板 1 项，两板各 3 项未连接。DRC 差异及回填前后铜区比较均逐字节匹配首轮归档。当前脚本的 `compare-zones` 和 `compare-drc` 也通过原有结果对照。本轮仅执行主机 CAD 检查，未进行实板测试。无提交或推送。
