# fix5 主机 CAD 检查记录（2026-12-11）

**整体签核、实板签核均未通过，禁止制造、装配、上电。**

以下四项仍待确认：

1. J2 采购来料凭证。
2. 受控客户图。
3. 装配书面许可。
4. SSD 端链路训练。

证据日期为 **2026-12-11**，工具为 **KiCad 10.0.8**。提交和设计文件属于**来源**。DRC/ERC 报告及板图量测属于**主机测试**，证据等级为「主机 CAD（KiCad DRC/ERC）」。本记录无仿真证据、无实板测量证据、无现场反馈。

## 板文件身份与报告适用范围

| 来源 | 文件身份及适用范围 |
|---|---|
| fix5 终验候选板 | 本机 `repair2-20261211/final-verification/carrier-clean-sheet.kicad_pcb`，实测 SHA-256 `baf10a6ef58f4b2b4a0efca514b8ee9812b88524f6934909bf750ba5dd116c04`。终验 DRC（含原理图与 PCB 一致性）及下述可核实的板图量测对应这份板图。ERC 对应同目录的 `carrier-clean-sheet.kicad_sch`，SHA-256 为 `f49ead19694c19428e83b4a447d8e5ddde877e3c7e12f5cecb5a6660d555c378`。 |
| 产品仓提交 | `manyangshen/pcb-carrier` 提交 `8deb0e5adb390cf906e091fac3ead7c5ebf31f85`。该提交实际修改的是 `product/jetson-carrier-v1/CLEAN_SHEET_IN_PROGRESS/carrier-clean-sheet.kicad_pcb`，提交中的该板文件与终验候选板 SHA-256 相同。该目录的原理图及项目文件哈希与终验副本不同，产品仓工程配置下的 DRC/ERC 结果归属待核。 |
| 产品仓落板文件 | 同一提交的 `product/jetson-carrier-v1/jetson-orin-baseboard.kicad_pcb`，实测 SHA-256 `a715eb59182800d19bd77498ba22dd44a9bae4dad309d7678771b5d37e1c4c75`。它与候选板的 SHA-256 不同，造成内容差异的具体原因未核实。该文件对应的 DRC、板图量测及其配套原理图的 ERC 归属待核，需补充绑定到这些输入的报告和量测。 |

## 主机检查结果

证据入口是这台机器的本地目录 `~/pcb-pcie-20261206/fix5-inputs/`。以下路径均相对于该目录，可在本机用下文命令打开。JSON 未收录在知识库内。

| 检查项 | 数量 | 原始报告及字段 |
|---|---:|---|
| DRC 几何违规 | **0** | `repair2-20261211/final-verification/drc.json` 的 `violations` |
| DRC 未连接项 | **0** | 同一 DRC 报告的 `unconnected_items` |
| 原理图与 PCB 一致性问题 | **0** | 同一 DRC 报告的 `schematic_parity` |
| ERC 全严重度违规 | **0** | `repair2-20261211/final-verification/erc.json` 的各页 `sheets[].violations` |

DRC JSON 记录时间为 `2026-12-11T10:43:33`，文件 SHA-256 为 `23fac89780184500dd8b28a215489c69a4408ae864b28db2c50bfa2ac7946663`。ERC JSON 记录时间为 `2026-12-11T10:43:37`，文件 SHA-256 为 `07a4302f833eae42a6acce97839279558e11ec82806cb6a614641e6fd99ec988`。全严重度覆盖报告列出的错误、警告和排除项，ERC 仍按归档工程设置跳过 `ignored_checks` 所列的规则。

**第 5 步整板未连接项累计为 75 → 71 → 0。**

| 阶段 | 未连接项 | 适用对象与证据 |
|---|---:|---|
| 第 5 步起点 | 75 | `repair-20261211/00-baseline/drc.json` 及同目录板图，SHA-256 为 `4c0066a85d6988027e1ba2febc211adf6d0c502e9359f690b09a4c524bf1eb72`。见 `repair-sol-20261211.md` 的“逐簇实测”。 |
| 接通参考时钟、PERST 和 CLKREQ 后 | 71 | `repair-20261211/final-verification/drc.json` 与 `repair2-20261211/01-baseline/drc.json`，两份报告各自同目录板图的 SHA-256 均为 `a14da17a1e8b4f3bf07f12b046680e377f40fdb20aee12d6c696747c17abf652`。 |
| 余下网络布线后 | 0 | `repair2-20261211/final-verification/drc.json`，对应上表中的 fix5 终验候选板。见 `repair2-sol-20261211.md` 的“逐网消除与每次试板”。 |

两份 2026-12-06 的历史签核保留各自的阶段口径。布局检查点的整板未连接项为 **176 → 225**，电源布线阶段为 **225 → 91**。[布局检查点签核](pcb-integration-step1-signoff-2026-12-06.md) · [电源布线签核](pcb-power-routing-signoff-2026-12-06.md)

## 局部板图量测

`repair2-20261211/final-verification/checks.json` 是候选板的主机量测原始记录，`repair2-sol-20261211.md` 的“终板回归实测”是对应摘要。下表的 JSON 字段可定位读数，间距字段所在对象还记录了铜层、对象及 UUID。mate 指差分对 P、N 两线的间距，skew 是两线的布线长度差。

| 量测对象 | 读数、门限与余量 | 证据位置及核实状态 |
|---|---|---|
| RX3 接入段 mate 间距 | **0.154823593 mm**，门限 0.140 mm，余 +0.014823593 mm | `watch.RX3_access.mm`，候选板数值已对照原始记录。 |
| RX3 主线 mate 间距 | **0.147468744 mm**，门限 0.140 mm，余 +0.007468744 mm | `pairs.RX3.mate.mm`，候选板数值已对照原始记录。 |
| RX3 分段长差（skew） | **1.4550515459177404e-08 mm** | `pairs.RX3.skew`，候选板数值已对照原始记录。 |
| TXB_2 最差间距（worst） | **0.202124203 mm**，门限 0.20 mm，余 +0.002124203 mm | `pairs.TXB_2.worst.mm`，候选板数值已对照原始记录。 |
| TXB_2 分段长差 | **0.004638548324333414 mm** | `pairs.TXB_2.skew`，候选板数值已对照原始记录。 |
| TXB_1 J2 端部铜边距 | 任务给值 **0.242712678 mm**，门限 0.24 mm，余约 **+2.713 μm**。候选板原始值为 **0.24271287790885732 mm**，摘要显示 0.242712878 mm，余量取三位小数同为 +2.713 μm。 | `watch.J2.mm`。**任务给值归属待核**，缺少支持该精确值的原始量测或探针记录。 |
| TXB_1 P 端接入原零余量 | **未独立核实，原项仍待核。** | `diagnosis-astra.md` 的“每次回查及紧余量”记录了这一疑点。原探针及其适用板版本归属待核。 |
| TXB_1 P 端接入替代基准 | **0.244399180 mm**，门限 0.24 mm，余 +0.004399180 mm | `watch.access.mm`，候选板替代探针数值已对照原始记录。原零余量疑点仍待确认。 |

## 怎样读这些零

DRC（设计规则检查）按工程配置检查板图，几何违规为 0 表示本次未报告违反这些规则的间距、线宽等几何问题。旧电源签核的几何违规为 0 而整板仍有 91 项未连接，所以还要单独查应相连的点是否接通。即使 fix5 两项都为 0，实物装配、电气性能和 SSD 链路训练仍需各自的证据。

一致性检查比对 PCB 与原理图，查看两份设计记录是否对应。ERC（电气规则检查）按配置检查原理图中的连接与引脚类型等问题。ERC 为 0 表示本次按已启用的规则未报告违规，输入是原理图设计文件。

## 在本机复核与复跑

先读取提交中的文件内容来核板，避免把工作区副本混入比对。再从本机归档打开报告，确认时间、工具版本、原始计数与量测字段。以下命令使用本机产品仓和归档路径。

```bash
set -o pipefail
product_commit=8deb0e5adb390cf906e091fac3ead7c5ebf31f85
fix5_evidence=~/pcb-pcie-20261206/fix5-inputs
fix5_final="$fix5_evidence/repair2-20261211/final-verification"

git -C ~/pcb-carrier diff-tree --no-commit-id --name-status -r "$product_commit"
for board in \
  product/jetson-carrier-v1/CLEAN_SHEET_IN_PROGRESS/carrier-clean-sheet.kicad_pcb \
  product/jetson-carrier-v1/jetson-orin-baseboard.kicad_pcb
do
  printf '%s  ' "$board"
  git -C ~/pcb-carrier cat-file blob "$product_commit:$board" | sha256sum
done
sha256sum "$fix5_final"/{carrier-clean-sheet.kicad_pcb,carrier-clean-sheet.kicad_sch,drc.json,erc.json}
jq . "$fix5_final"/{drc,erc}.json
jq '{RX3: .pairs.RX3, TXB_2: .pairs.TXB_2, watch}' "$fix5_final/checks.json"
```

复跑时把终验工程复制到临时目录，连同项目设置、规则、本地库和库表一起使用，以保留原检查条件。下面的 KiCad 路径来自归档命令 `drc.command` 与 `erc.command`，路径变动时使用实际的 10.0.8 可执行文件。量测脚本会在临时副本生成 `checks.json`，用来核对紧余量。

```bash
set -e
fix5_cli=/tmp/AppDir/bin/kicad-cli
test "$("$fix5_cli" version)" = 10.0.8
fix5_recheck=$(mktemp -d)
cp -a "$fix5_final/." "$fix5_recheck/"
(
  cd "$fix5_recheck"
  "$fix5_cli" pcb drc --schematic-parity --format json --severity-all \
    --all-track-errors --exit-code-violations -o drc.json carrier-clean-sheet.kicad_pcb
  "$fix5_cli" sch erc --format json --severity-all --exit-code-violations \
    -o erc.json carrier-clean-sheet.kicad_sch
  PYTHONPATH=/tmp/AppDir/shared/lib/python3.11/dist-packages \
    /tmp/AppDir/bin/python3.11 -B "$fix5_evidence/repair-20261211/check.py" .
)
printf '%s\n' "$fix5_recheck"
```
