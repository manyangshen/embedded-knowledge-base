# fix5 主机 CAD 检查记录（2026-12-11）

产品提交 `8deb0e5` 的报告归属已于 2026-12-14 核实，见文末[产品工程检查记录](#2026-12-14-产品工程检查记录)。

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
| fix5 终验候选板 | 本机 `repair2-20261211/final-verification/carrier-clean-sheet.kicad_pcb`，实测 SHA-256 `baf10a6ef58f4b2b4a0ecfa514b8ee9812b88524f6934909bf750ba5dd116c04`。终验 DRC（含原理图与 PCB 一致性）及下述可核实的板图量测对应这份板图。ERC 对应同目录的 `carrier-clean-sheet.kicad_sch`，SHA-256 为 `f49ead19694c19428e83b4a447d8e5ddde877e3c7e12f5cecb5a6660d555c378`。 |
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

## 2026-12-14 产品工程检查记录

**来源。** KiCad 工程 `carrier-clean-sheet` 取自 `/data/home/pcb-carrier` 的提交 `8deb0e5adb390cf906e091fac3ead7c5ebf31f85`，子目录为 `product/jetson-carrier-v1/CLEAN_SHEET_IN_PROGRESS`。从提交对象枚举并逐一读取 Git blob，两个临时导出及两份 manifest 都与全部 37 个文件的路径和字节摘要相符。按 `.kicad_pcb`、`.kicad_sch`、`.kicad_pro`、`.kicad_dru`、`.kicad_sym`、`.kicad_mod` 和两张库表选出 34 个 CAD 输入，其中只有原理图和工程配置与 12 月 11 日终验归档不同。归档目录为 `/data/home/pcb-pcie-20261206/fix5-inputs/repair2-20261211/final-verification`。同一产品提交里的 `jetson-orin-baseboard.kicad_pcb` 属于上文第三个对象，其检查归属仍待核。

| `carrier-clean-sheet` 输入 | 产品提交 SHA-256 | 终验归档 SHA-256 |
|---|---|---|
| PCB 板图 `.kicad_pcb` | `baf10a6ef58f4b2b4a0ecfa514b8ee9812b88524f6934909bf750ba5dd116c04` | `baf10a6ef58f4b2b4a0ecfa514b8ee9812b88524f6934909bf750ba5dd116c04` |
| SCH 原理图 `.kicad_sch` | `a33cb27239c7c04ae0398550ff8e6065bb7f57c8e8872559c58dbb131ba0c758` | `f49ead19694c19428e83b4a447d8e5ddde877e3c7e12f5cecb5a6660d555c378` |
| PRO 工程配置 `.kicad_pro` | `e9fe57789e3ab3d1ce3042313831c6f9d96e8ba8cb78830aed9708d23739cc27` | `0433ba434d13297b751c0559f32a6dd97bb55097636bbbf9e3d5d52c10642f38` |
| 自定义规则 `.kicad_dru` | `0754d7f6ac16ff73c2f17a1e8dacb951d1c3af3bb20669a88301b97595ddc0dd` | `0754d7f6ac16ff73c2f17a1e8dacb951d1c3af3bb20669a88301b97595ddc0dd` |

### 工程师查阅结果与运行环境

**主机测试／CAD。** 两组报告的 `source` 均为 `carrier-clean-sheet.kicad_pcb`（DRC）和 `carrier-clean-sheet.kicad_sch`（ERC）。两组均记录 KiCad **10.0.8**，严重度范围均为 `error`、`warning`、`exclusion`。

| 工程及证据 | DRC 几何 `violations` | DRC 未连接 `unconnected_items` | DRC 一致性 `schematic_parity` | ERC 各页 `violations` 合计 | KiCad DRC / ERC 退出码 |
|---|---:|---:|---:|---:|---:|
| 12 月 11 日终验归档，回读归档 `drc.json`、`erc.json` 和 `*.exit` | 0 | 0 | 0 | 0 | 0 / 0 |
| 12 月 14 日产品提交，实跑 [DRC](../evidence/pcb-fix5-product-8deb0e5/drc.json) 与 [ERC](../evidence/pcb-fix5-product-8deb0e5/erc.json) | **87** | **0** | **16** | **0** | **5 / 0** |

- **主机测试／CAD，DRC 几何。** 87 条均为 `clearance`、严重度 `error`，报告均指向 `Default` 网类的 `0.2000 mm` 阈值。例如，`In2.Cu` 上 `/PCIE0_RX3_P` 与 `/PCIE0_RX3_N` 的两条走线报 `0.1980 mm`。各对象的描述、坐标、UUID 和实测间距见原始 DRC。
- **主机测试／CAD，DRC 一致性。** 16 条均为 `net_conflict`、严重度 `warning`，落在 J2 的 5、7、11、13、17、19、23、25、29、31、35、37、41、43、47、49 号焊盘。例如，5 号焊盘在板图上接 `/PCIE0_RX3_P`，原理图给出 `/PCIE0_RX3_N`。对象和网络见原始 DRC 的 `schematic_parity`。
- **主机测试／CAD，忽略项。** 两组 DRC 的 `ignored_checks` 都是 `[]`。两组 ERC 都跳过 `single_global_label`、`four_way_junction`、`simulation_model_issue`、`footprint_filter`。产品 ERC 的零来自这次实跑，表示已启用的规则在报告所列原理图页上未报告违规。共享 PCB 的字节相同不足以复用终验工程的任何一项结果。

**来源／运行环境。** 本次使用 Linux x86_64 上的 `/tmp/AppDir/bin/kicad-cli`，其可执行文件 SHA-256 为 `18d970f56eca2c527ffd3993b161b6bc340055129db14b394a77cb67d8bbfff9`。用知识库基准 `8b8aea4a40c5803f75086651798d8c6d74b4c466` 原版 [取证工具](../tools/kicad_evidence.py) 执行。工程 `fp-lib-table` 通过 `${KIPRJMOD}` 指向本地 `antmicro-footprints.pretty`、`MountingHole.pretty`、`Capacitor_SMD.pretty`、`Jumper.pretty`、`r5.pretty`。工程 `sym-lib-table` 同样指向本地 `Device-local.kicad_sym`、`antmicroSoMConnectors.kicad_sym`、`antmicroPciConnectors.kicad_sym`、`Jumper-local.kicad_sym`、`r5-local.kicad_sym`。本机用户库表位于 `~/.config/kicad/10.0/`，分别委托到 `${KICAD10_TEMPLATE_DIR}/fp-lib-table` 与 `${KICAD10_TEMPLATE_DIR}/sym-lib-table`。manifest 固定工程内库及库表，系统库和用户配置未纳入固定范围。

**来源／报告完整性。** 产品 [manifest](../evidence/pcb-fix5-product-8deb0e5/manifest.json) 独立固定的 SHA-256 为 `fdab29058750b93953f087b2bc7c206a5287b7fc75fda799345d57a5e83ab37b`。首次 DRC 为 `2026-12-14T02:34:40`，SHA-256 为 `beee9ca264ef1aaf00e9dd184f6dfb03a27dfe86a0897d23efe897e993c41971`。首次 ERC 为 `2026-12-14T02:34:43`，SHA-256 为 `59151cf3127a890cccd7a98ff014021a5677a1f7b7c5cda4c637e15a64836ca7`。命令在工具复制的工程目录中执行，参数如下。

```bash
/tmp/AppDir/bin/kicad-cli pcb drc --schematic-parity --all-track-errors --format json --severity-all --exit-code-violations -o ../drc.json carrier-clean-sheet.kicad_pcb
/tmp/AppDir/bin/kicad-cli sch erc --format json --severity-all --exit-code-violations -o ../erc.json carrier-clean-sheet.kicad_sch
```

**主机测试／CAD，复跑。** 使用另一个空目录重新导出同一提交并实跑，两次取证工具均退出 `1`。对照两次 JSON，四项计数、规则、严重度、对象内容及所列忽略项一致。反例仅换成终验 SCH，保持 PCB 字节相同，校验原产品交付报告时退出 `2`，输出 `UNVERIFIED: input set, hash or version mismatch`。

### 初学者从仓库根目录复跑

以下各步在同一个新 Bash 中依次执行。若某一步触发 `set -e` 终止，先查该步输入或工具。

1. **认工程。** PCB 保存板图和布线，SCH 保存原理图和设计连接，PRO 保存工程配置。用固定提交和子目录认出这三份配套文件。预期显示同名的三个文件和版本 `10.0.8`，缺文件或版本不同则停在此步。

   ```bash
   set -eo pipefail
   REV=8deb0e5adb390cf906e091fac3ead7c5ebf31f85
   SUB=product/jetson-carrier-v1/CLEAN_SHEET_IN_PROGRESS
   PRODUCT=/data/home/pcb-carrier
   CLI=/tmp/AppDir/bin/kicad-cli
   A=/data/home/pcb-pcie-20261206/fix5-inputs/repair2-20261211/final-verification
   OUT=evidence/pcb-fix5-product-8deb0e5
   PIN=fdab29058750b93953f087b2bc7c206a5287b7fc75fda799345d57a5e83ab37b
   for ext in pcb sch pro; do
     git -C "$PRODUCT" cat-file -e "$REV:$SUB/carrier-clean-sheet.kicad_$ext"
   done
   git -C "$PRODUCT" ls-tree --name-only "$REV:$SUB" -- \
     carrier-clean-sheet.kicad_pcb carrier-clean-sheet.kicad_sch carrier-clean-sheet.kicad_pro
   version=$("$CLI" version)
   printf '%s\n' "$version"
   test "$version" = 10.0.8
   ```

2. **导出并核对输入。** 复制提交内整棵子树，并用 Git blob 校验临时目录与交付 manifest 的每个输入。预期打印 `37 inputs`。导出失败、文件缺失或摘要不符时停在此步。

   ```bash
   T=$(mktemp -d)
   mkdir "$T/input"
   git -C "$PRODUCT" archive "$REV:$SUB" | tar -xf - -C "$T/input"
   git show 8b8aea4a40c5803f75086651798d8c6d74b4c466:tools/kicad_evidence.py > "$T/kicad_evidence.py"
   python3 -B - "$PRODUCT" "$REV:$SUB" "$T/input" "$OUT" "$PIN" <<'PY'
   import hashlib
   import json
   from pathlib import Path
   import subprocess
   import sys

   product, tree, project, out, pin = sys.argv[1:]
   project = Path(project)
   manifest = (Path(out) / 'manifest.json').read_bytes()

   def git(*args):
       return subprocess.check_output(['git', '-C', product, *args])

   def digest(data):
       return hashlib.sha256(data).hexdigest()

   names = git('ls-tree', '-r', '-z', '--name-only', tree).decode().split('\0')[:-1]
   expected = {name: digest(git('cat-file', 'blob', f'{tree}/{name}')) for name in names}
   actual = {p.relative_to(project).as_posix(): digest(p.read_bytes())
             for p in project.rglob('*') if p.is_file()}
   assert len(expected) == 37 and actual == expected
   assert digest(manifest) == pin and json.loads(manifest)['inputs'] == expected
   print(f'{len(expected)} inputs')
   PY
   ```

3. **跑检查。** 在刚导出的工程上生成新的 DRC、ERC 和 manifest。预期工具打印两个报告的退出码 `5 / 0`，取证工具本身退出 `1`。工具退出 `2` 或缺报告时停下并保留错误输出。

   ```bash
   rc=0
   python3 -B "$T/kicad_evidence.py" run "$T/input" carrier-clean-sheet \
     "$T/result" --cli "$CLI" || rc=$?
   printf '取证工具退出码 %s\n' "$rc"
   test "$rc" -le 1
   ```

4. **读四项。** DRC 的三个数组分别表示几何违规、未连接项、一致性问题。ERC 按页累计。预期依次打印 `87`、`0`、`16`、`0`。缺字段、空 ERC 页数组或计数、规则、严重度、对象与交付不同，停下来核对环境与输入并记录差异。复跑时间戳可以不同。

   ```bash
   jq -e 'def count: if type == "array" then length else error("expected an array") end;
          (.violations, .unconnected_items, .schematic_parity) | count' "$T/result/drc.json"
   jq -e '.sheets | select(type == "array" and length > 0)
          | map(.violations | if type == "array" then length else error("expected violations") end)
          | add' "$T/result/erc.json"
   jq -r '.violations[], .schematic_parity[] | [.type, .severity] | @tsv' "$T/result/drc.json" | sort | uniq -c
   ```

5. **判断停点。** 用固定摘要校验交付件，预期退出 `1`，表示这份证据含 DRC 发现。随后只替换临时副本的 SCH，预期退出 `2` 且明确指向输入不符。任何不同的退出码或消息都先核查，尤其不能把其他类型的校验失败当作错配反例成立。

   ```bash
   rc=0
   python3 -B "$T/kicad_evidence.py" verify "$T/input" "$OUT" "$PIN" || rc=$?
   printf '交付校验退出码 %s\n' "$rc"
   test "$rc" = 1

   cp -a "$T/input" "$T/mismatch"
   cp "$A/carrier-clean-sheet.kicad_sch" "$T/mismatch/"
   cmp "$T/input/carrier-clean-sheet.kicad_pcb" "$T/mismatch/carrier-clean-sheet.kicad_pcb"
   rc=0
   python3 -B "$T/kicad_evidence.py" verify "$T/mismatch" "$OUT" "$PIN" \
     > "$T/mismatch.log" 2>&1 || rc=$?
   cat "$T/mismatch.log"
   printf '错配校验退出码 %s\n' "$rc"
   test "$rc" = 2
   rg -Fx 'UNVERIFIED: input set, hash or version mismatch' "$T/mismatch.log"
   ```

### 新 Codex 会话入口

任务入口用「fix5 产品提交的 ERC 能否复用终验零值」。按上面的命令从只读产品仓的固定提交导出到 `/tmp`，用基准原版工具复跑并执行 SCH 错配反例。对照新旧原始 JSON 的四项计数、规则、严重度和对象，再用固定摘要校验交付。交付字段包括提交及子树、全部输入摘要、KiCad 版本和库环境、两个报告与报告摘要、严重度与忽略项、KiCad 和取证工具的退出码、错配消息及证据等级。发现违规就列出规则和对象，证据不足就报告具体缺项和失败输出。

本批允许修改的知识库路径仅为下列四个。

- `docs/pcb-fix5-cad-status-2026-12-11.md`
- `evidence/pcb-fix5-product-8deb0e5/manifest.json`
- `evidence/pcb-fix5-product-8deb0e5/drc.json`
- `evidence/pcb-fix5-product-8deb0e5/erc.json`

**仿真、实板测量、现场反馈。** 本批三类均无新增证据。**整体和实板签核仍未通过，禁止制造、装配、上电。** J2 来料凭证、受控客户图、装配书面许可、SSD 端链路训练四项仍阻塞。
