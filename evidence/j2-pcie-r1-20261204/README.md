# J2 PCIe RX0 局部恢复核验

- **请求模型** `gpt-6.2-sol`
- **请求推理档** `high`
- **输入提交** `c700251`（`c7002513f9a309f205d86a0962ec16aedf3d2f41`，知识库）
- **产物路径** `evidence/j2-pcie-r1-20261204/`
- **日期** 2026-12-04

本页和配套 JSON 记录首轮结果。当前脚本已加入 NVIDIA 的 0.15 mm 对内偏斜限值，原始板的 RX0 复跑为违规，退出 1。 [第二轮偏斜复跑](../../docs/quality-upgrade-round2-skew-2026-12-04.md)

原始板上的 `/PCIE0_RX0_P` 和 `/PCIE0_RX0_N` 均有完整的 J15–J2 端点路径，通过已确认的线宽下限和同层 P/N 线段净距检查。候选只将 P 腿一段线从 0.200 mm 缩至 0.080 mm，保持两腿路径和 1.664115 mm 的长度偏斜。检查脚本与 KiCad DRC 命中同一段的板级最小线宽违规。现板缺少偏斜或等长限值，偏斜仅报告测量值。

## 输入快照和 J2 网络

产品文件只读使用，源目录为 `/data/home/pcb-carrier/product/jetson-carrier-v1/CLEAN_SHEET_IN_PROGRESS/`。产品仓库 HEAD 为 `1788fa55d97664eec6176f79e6aa9ae866259cd1`。下文的板文件行号均对应未回填的原始快照；运行前后产品 PCB、工程规则和原理图的 SHA-256 一致。工作板保留在 `/tmp/j2-pcie-r1-20261204.1sVjwd/`。

| 文件或工作副本 | SHA-256 |
| --- | --- |
| 原始 `carrier-clean-sheet.kicad_pcb` | `5925439af7175d7157183853117303d93822262ad0d08a1a7650ca57b48f99e5` |
| `carrier-clean-sheet.kicad_pro` | `e9fe57789e3ab3d1ce3042313831c6f9d96e8ba8cb78830aed9708d23739cc27` |
| `carrier-clean-sheet.kicad_dru` | `5061562735afd0a9ce2af5549a5b8ddddb3527fa7794387292a06868380ca6d1` |
| `carrier-clean-sheet.kicad_sch` | `6b3b00401a3e465210227e67310d4dd3889c950a1b3f88487ca7dcc6a2c14651` |
| 候选 PCB，回填前 | `2e045ba1509a045cbab0fcc4e5871c0eff410012444de2c1484c4fe6e5f7c7de` |
| 原始 PCB，回填后 | `13d8034082cf3c3b4243d2158f531543c4cb3ca707753eb295af07b163a1000f` |
| 候选 PCB，回填后 | `0e15095dd0b69f2ef5736502029f3d1116f7af3a4ebeceb201bdd17b98f7a3b5` |

J2 封装起始于 `carrier-clean-sheet.kicad_pcb:40398–40405`。以下网络名逐个取自该封装的焊盘 `net` 字段。TX 在 J2 侧使用串联电容之后的 `/C_` 网名。

| J2 差分对 | P 网及 J2 焊盘 | N 网及 J2 焊盘 | 板文件 P / N 行号 |
| --- | --- | --- | --- |
| **RX0（本次核验）** | `/PCIE0_RX0_P`，43 | `/PCIE0_RX0_N`，41 | 48876 / 48858 |
| RX1 | `/PCIE0_RX1_P`，31 | `/PCIE0_RX1_N`，29 | 48768 / 48750 |
| RX2 | `/PCIE0_RX2_P`，19 | `/PCIE0_RX2_N`，17 | 48660 / 48642 |
| RX3 | `/PCIE0_RX3_P`，7 | `/PCIE0_RX3_N`，5 | 48552 / 48534 |
| TX0 | `/C_PCIE0_TX0_P`，49 | `/C_PCIE0_TX0_N`，47 | 48930 / 48912 |
| TX1 | `/C_PCIE0_TX1_P`，37 | `/C_PCIE0_TX1_N`，35 | 48822 / 48804 |
| TX2 | `/C_PCIE0_TX2_P`，25 | `/C_PCIE0_TX2_N`，23 | 48714 / 48696 |
| TX3 | `/C_PCIE0_TX3_P`，13 | `/C_PCIE0_TX3_N`，11 | 48606 / 48588 |
| REFCLK | `/PCIE0_CLK_P`，55 | `/PCIE0_CLK_N`，53 | 48984 / 48966 |

RX0 是无串接器件的已布直连对。P 腿从 J15.133（板文件 37965–37972）到 J2.43（48872–48879），N 腿从 J15.131（37947–37954）到 J2.41（48854–48861）。板上走线与过孔见 51488–51687。

## 约束及出处

| 检查项 | 数值与适用范围 | 出处 |
| --- | --- | --- |
| 板级最小线宽 | **0.100 mm**，适用于所选两腿各线段，脚本逐段检查 | `carrier-clean-sheet.kicad_pro:141–160`，`min_track_width` 在 156 |
| 异网铜净距 | 板级下限 **0.100 mm**，`Default` 类净距 **0.200 mm**。脚本以 **0.200 mm** 比较同层 P/N 线段的最小边缘间距 | `.kicad_pro:143,273–300`，`clearance` 在 277；板中未见嵌入网类定义，工程只有 `Default`，显式和模式分配均为空 |
| 默认差分布线值 | 差分线宽 **0.200 mm**、线间距 **0.250 mm**、过孔间距 **0.250 mm**。这些是 `Default` 布线目标，未设差分尺寸的强制上下限 | `.kicad_pro:72,273–300`，数值在 278–280 |
| RX0 / J2 PCIe 专用规则 | **缺失**。无专用差分线宽或间距上下限、未耦合长度上限、等长目标或偏斜上限。严重度字段和调线形状参数未给出限值 | `carrier-clean-sheet.kicad_dru:1–6` 全文；`.kicad_pro:72,85–86,102,120,209–236,273–300,327–332` |
| 板边和连接器焊盘 | 铜至板边 **1.000 mm**；J2 同一个封装内的焊盘对最小净距 **0.150 mm**。由 KiCad 检查，焊盘对规则的两端都须是 Pad | `carrier-clean-sheet.kicad_dru:2,4–6` |

知识库要求按网络、层、走线、过孔和端点追溯完整路径，披露长度口径，重填后按对象逐条对比 DRC。参考 [通道追踪检查单第 7–10、15–18、24 行](../../docs/deep/pcb-channel-change-review.md#L7) 和 [高速接口端点审计第 3–11 行](../../docs/pcb-endpoint-and-reference-scope.md#L3)。

早期 J2 边界删线证据来自另一块上游工程，其 `85Ohm-diff_PCIE` 规则内层首选线宽/间距为 0.160/0.138 mm，外层为 0.155/0.144 mm，未耦合 2 mm 上限写在注释中。当前产品没有该网类或规则匹配，所以这组历史值不参与本轮判定。参考 [历史 J2 README 第 3、17–23 行](../pcb-engineering-20261203/j2/README.md#L3) 和 [历史规则第 106–125 行](../pcb-engineering-20261203/j2/jetson-orin-baseboard.kicad_dru#L106)。

## 端点图、长度和候选违规

[检查脚本](check_j2.py)使用 Python 标准库，将坐标转为整数纳米，以（层、端点坐标）建图。它检查焊盘中心与线段端点是否重合，并按过孔跨层范围接通同坐标的各走线层。每腿要求两个预期焊盘同属一个无分支路径。平面长度为线段中心线长度之和。另按板文件 42–159 的叠层，从过孔两实际接入铜层的中面计算垂直跨度，排除过孔存根、封装内部和介质传播延迟。本脚本的适用范围是本对的直线段、矩形 SMD 焊盘、中心端点和通孔，异层线段、过孔圆环、焊盘和铜区不进入同层线段净距计算。

| 两块板结果相同的测量项 | P 腿 | N 腿 |
| --- | --- | --- |
| 端点图 | J15.133 → J2.43，连通，1 个连通分量 | J15.131 → J2.41，连通，1 个连通分量 |
| 线段 / 过孔 | 9 / 3 | 10 / 3 |
| 平面长度 | 56.485576 mm | 58.149691 mm |
| 垂直跨度合计 | 1.565000 mm | 1.565000 mm |
| 含过孔的几何长度 | 58.050576 mm | 59.714691 mm |
| P/N 绝对偏斜 | 1.664115 mm（平面） | 1.664115 mm（含过孔） |

两板实测最小同层 P/N 线段边缘净距均为 F.Cu **0.300 mm**、B.Cu **0.301 mm**、In3.Cu **16.3152 mm**，均通过 0.200 mm 净距下限。上述净距只覆盖两腿同层的直线段，差分耦合状态未判定。

- **原始**：线段均为 0.200 mm，两腿通过端点图、线宽下限和线段净距检查，脚本退出 0。[检查输出](original-check.json)
- **候选**：`/PCIE0_RX0_P` 的 In4.Cu 线段 `5e84c4a9-fc29-4b40-ae57-84a27308566b` 从 (55.1658, 25.1672) 到 (73.4897, 25.1672) mm，宽度从 0.200 改为 **0.080 mm**。脚本报出 `board_min_track_width`，实测比 0.100 mm 下限少 0.020 mm，退出 1。端点、网络、过孔和走线路径保持原样。[检查输出](candidate-check.json) · [候选补丁](candidate.patch)

## 重填铜、DRC 和保护区

用 KiCad CLI **10.0.8** 分别在两块工作板执行回填、保存、全严重度检查及原理图一致性检查。报告的内部运行时间保留为主机 UTC 2026-12-03 17:20:13 和 17:20:16，文件头日期按任务指定记录。两次 CLI 退出 5，均有 DRC 项；以下将 `violations` 与 `unconnected_items` 分列。

| 报告区或规则类型 | 原始 | 候选 | 差异 |
| --- | ---: | ---: | --- |
| `violations` 错误合计 | 0 | 1 | 新增 1 |
| └ `track_width`（错误） | 0 | 1 | 上述同一 UUID，0.0800 mm 对 0.1000 mm |
| `violations` 警告 / 排除项 | 0 / 0 | 0 / 0 | 无 |
| `unconnected_items`（错误） | 3 | 3 | 三条逐项相同 |
| `schematic_parity` | 0 | 0 | 无 |
| `ignored_checks` | 0 | 0 | 无 |

三条既有未连接为 `/PCIE0_RX1_P`（J15.139 → J2.31）、`/PCIE_WAKE`（J15.179 → J2.54）、`/PCIE0_PERST`（J15.181 → J2.50）。逐项比较按报告区、类型、严重度、说明及每个对象 UUID、坐标和说明匹配，保留重复项计数。结果为 3 条保留、1 条新增、0 条消除。[原始 DRC](original-drc.json) · [候选 DRC](candidate-drc.json) · [逐项差异](drc-diff.json)

回填前和回填后，原始与候选各有 3 个 `/GND` 铜区（In1.Cu、In3.Cu、In6.Cu，板文件 54104、54916、55726），0 个 `keepout`。按板级及封装内 `zone` 的 UUID 对比，新增、删除、修改定义均为 0。回填时原始板的 3 区缓存均重算；两板回填后的缓存相同，保存后的 PCB 文本也仅差上述线宽一行。[回填前铜区差异](zones-before-refill.json) · [回填后铜区差异](zones-after-refill.json)

## 复现

从知识库根目录执行。下例提取首轮归档脚本，优先使用主机上的 KiCad 10.0.8 AppImage 解包版。`KICAD_CLI` 可指定同版本的其他安装。所有新工作文件均写入新建的临时目录。

```bash
set -eu
product=/data/home/pcb-carrier/product/jetson-carrier-v1/CLEAN_SHEET_IN_PROGRESS
evidence="$PWD/evidence/j2-pcie-r1-20261204"
work=$(mktemp -d /tmp/j2-pcie-r1-replay.XXXXXX)
cli=${KICAD_CLI:-/tmp/AppDir/usr/bin/kicad-cli}
board=carrier-clean-sheet.kicad_pcb
git show 877235a:evidence/j2-pcie-r1-20261204/check_j2.py > "$work/check_j2.py"
export XDG_CONFIG_HOME="$work/config" XDG_CACHE_HOME="$work/cache"
export XDG_STATE_HOME="$work/state" XDG_DATA_HOME="$work/data"
mkdir -p "$XDG_CONFIG_HOME/kicad/10.0"
for table in fp-lib-table sym-lib-table; do
  if [ -f "$HOME/.config/kicad/10.0/$table" ]; then
    cp "$HOME/.config/kicad/10.0/$table" "$XDG_CONFIG_HOME/kicad/10.0/"
  fi
done

for mode in original candidate; do
  mkdir "$work/$mode"
  cp -r "$product"/carrier-clean-sheet.kicad_{pcb,pro,dru,sch} \
    "$product"/*.pretty "$product"/*.kicad_sym \
    "$product"/{fp-lib-table,sym-lib-table} "$work/$mode/"
done
(cd "$work/candidate" && patch --batch --forward --fuzz=0 -p0 < "$evidence/candidate.patch")

python3 "$work/check_j2.py" check "$work/original/$board" > "$work/original-check.json"
candidate_status=0
python3 "$work/check_j2.py" check "$work/candidate/$board" > "$work/candidate-check.json" || candidate_status=$?
test "$candidate_status" -eq 1
python3 "$work/check_j2.py" compare-zones "$work/original/$board" "$work/candidate/$board" \
  > "$work/zones-before-refill.json"

for mode in original candidate; do
  (
    cd "$work/$mode"
    status=0
    "$cli" pcb drc --refill-zones --save-board --all-track-errors --severity-all \
      --schematic-parity --exit-code-violations --format json -o "$work/$mode-drc.json" "$board" || status=$?
    test "$status" -eq 5
  )
done
python3 "$work/check_j2.py" compare-drc "$work/original-drc.json" "$work/candidate-drc.json" > "$work/drc-diff.json"
python3 "$work/check_j2.py" compare-zones "$work/original/$board" "$work/candidate/$board" \
  > "$work/zones-after-refill.json"
printf '%s\n' "$work"
```

本轮是既有工具布线的 CAD 层恢复核验，候选是故意违规的对照副本。本轮未做新的自动布线或实板试验，阻抗、回流、链路性能和制造验收仍待验证。
