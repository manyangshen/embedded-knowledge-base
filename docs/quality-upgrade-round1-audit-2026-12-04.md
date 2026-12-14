# 全仓质量升级 · 首轮审计清单

| 记录项 | 值 |
| --- | --- |
| 请求模型 | gpt-6.2-astra |
| 请求推理档 | high |
| 输入提交 | `046cc76`（`046cc7670786e0dd909f64a2fceddaf3362d912f`） |
| 分支 | `pcb-reference-rules`，审计开始时 HEAD 与输入提交一致 |
| 产物路径 | `docs/quality-upgrade-round1-audit-2026-12-04.md` |
| 日期 | 2026-12-04（任务指定的审计日期） |

**首批有 3 项会影响工程决策。** 9 位 UART 缓冲预算可低估一半，PCB 参考铜重放脚本在负例失效时仍返回成功，第三步产品板的三个待核数字缺少本提交内可识别的同版报告。前两项有主机反例，第三项是签核证据缺口。

## 覆盖清单

以 `git ls-tree -r --name-only 046cc76` 盘点 549 个受控文件。下表的文件数是输入范围，抽查对象单列。依 `CONTRIBUTING.md:3,7–9` 保留原错和反例，依 `docs/batch-log-2026-12-03.md:429–430,438–439` 区分运行环境与证据边界，依 `docs/coverage-matrix.md:13–28,30–38` 区分导航、可执行任务和验证闭环。本轮没有目标板、产线、制造或上电试验。

| 领域 | 审过范围 | 未覆盖 | 待补证据 |
| --- | --- | --- | --- |
| 00-宝宝教学（7） | L01，F103C8T6 点灯的接线、生成、构建与观察 | 其余入门课、实际下载 | 固定板号、生成配置、构建记录、PA0 周期 |
| 01-基础知识（14） | L02，分编译、链接、缺符号反例 | 其他语言与电路主题、目标启动 | 目标 ELF、map 和上电初始化观测 |
| 02-进阶知识（56） | L03，I2C 开漏、RC 单位与速率判断。**三轮状态：D13 已补一条主机 TLS 1.3 服务身份验证链路，目标联网与业务授权待补。D14 已补一条主机验签与版本门槛链路，目标启动链、可信计数器和实板验证待补。** [三轮记录](quality-upgrade-round3-d13d14-2026-12-04.md) | SPI、CAN、其他专题及器件勘误逐页核查 | 有效上拉、总线电容、器件灌电流与接收端波形 |
| 03-企业级项目全流程（29） | L04，助理检索 PCB 设计清单到执行 C 示例。**二轮状态：D12 工业控制液位监测已补一条主机重放链路，目标实板及规范适用性待补。** [二轮记录](quality-upgrade-round2-coverage-2026-12-04.md) | 其余流程、产品级制造输出交叉审查 | 规则出处、实际工程输入、检查报告及例外 |
| 04-面试题库（11） | L05，C 结构体填充题到主机布局检查 | 其余题目、其他 ABI | 目标编译器、选项、同结构的偏移和大小 |
| 05-问题速查（20） | L06，地址 NACK 经诊断表回查合成波形第九位 | 真实间歇故障、其他故障卡 | 同一故障的波形、供电、触发与修复后同条件计数 |
| 06-开源项目索引（5） | L07，RT-Thread、Zephyr 两行与对应本地入口 | 其他候选，活跃度、许可及依赖逐版本核验 | 可固定的上游提交、BSP、最小构建产物 |
| 07-国产芯片（12） | L08，GD32 系列入口到迁移与等待周期依据 | 其他厂牌、具体硅修订与勘误适用性 | 完整料号、手册版次/表号、SDK 与目标 map |
| 08-工具链与调试（18） | L09，GCC/Makefile 文章到首次 dry-run | 其他 IDE、探针、交叉工具链 | 能执行的示例目录、依赖与链接失败记录 |
| examples（24） | L10，NET-01 前后版、接收器；P2，参考铜试件 | 物理无线链路、并发、任意 PCB 几何 | 真实 ACK/重传记录、目标板回归 |
| projects（27） | L11，联网网关 OTA 配置迁移与静默回默认值反例 | 其他三个项目、真实 bootloader 和 Flash | 逐持久化点断电、校准值读回、镜像和板号 |
| tools/eval（9 + 69） | L12，指定三项、公开路线与 UART 预算反例 | 保留集独立验收、其他工具逐输入域验证、远端 CI | 当前领域映射与验证层级的可复算全量报告、9 位存储单位 |
| PCB 相关 docs 与 evidence | P1–P3，端点/参考铜/通道文档，两个 evidence 目录的归档、报告和试件 | 第三步产品工程，所有中间布线轮次，SI、EMC、实板 | 同版产品工程/规则/库摘要、原始 DRC/ERC、未连接对象和处置 |

其余目录随仓盘点；助理和 skills 的相关入口随链路核读。站点、行业标准、上游项目全量状态及其余文档的逐行正确性未覆盖。未将已有未跟踪的 KiCad 状态文件、历史目录、锁文件和 `test_runner` 作为提交证据。

## 三项指定检查

在仓库根目录、写入本清单前运行。环境为 Linux x86_64、Python 3.13.5、GCC 14.2.0。下列错误取自本轮终端；集合打印顺序可随 Python 进程变化。

| 命令 | 退出码 | 实际结果与可采用的结论 |
| --- | ---: | --- |
| `python3 tools/check_links.py` | 0 | `失效链接: 0`。脚本 `tools/check_links.py:17–25` 跳过代码块、外部链接和纯锚点，有路径时只查文件存在。 |
| `python3 eval/count_coverage.py` | 1 | 领域映射相差 11 个 ID，脚本在输出任何领域统计前中止。见 M01。 |
| `python3 eval/count_verification_levels.py` | 1 | 在 NET-01 的层级值上中止，本提交没有由此命令生成的层级总数。见 M02。 |

**覆盖统计原始 stderr**

```text
Traceback (most recent call last):
  File "/data/home/embedded-knowledge-base/eval/count_coverage.py", line 37, in <module>
    raise ValueError(f'领域映射与文档不一致: {set(primary) ^ set(knowledge)}')
ValueError: 领域映射与文档不一致: {'ekb-doc-000191', 'ekb-doc-000199', 'ekb-doc-000196', 'ekb-doc-000190', 'ekb-doc-000192', 'ekb-doc-000194', 'ekb-doc-000195', 'ekb-doc-000193', 'ekb-doc-000197', 'ekb-doc-000198', 'ekb-doc-000200'}
```

**层级统计原始 stderr**

```text
Traceback (most recent call last):
  File "/data/home/embedded-knowledge-base/eval/count_verification_levels.py", line 30, in <module>
    raise ValueError(f"ID 或 verification_level 无效: {relative}")
ValueError: ID 或 verification_level 无效: docs/problems/net01-offline-recovery.md
```

## 代表性链路抽查

下列命令以 Bash 和仓库根目录为起点。复查检索排名时宜在单独目录还原输入提交，避免助理把后来新增的 Markdown 当成候选文章（遍历规则见 `assistant/assistant.py:86–104`）。

```sh
audit_base=$(mktemp -d)
git archive 046cc76 | tar -x -C "$audit_base"
# 需要 git ls-tree、git archive 或 git grep 的证据盘点命令仍在原仓库运行。
# 单独重放文章检索时可用 (cd "$audit_base" && python3 -B assistant/assistant.py search '兆易GD32' --top 1)
```

### L01 · 点灯教程到引脚与时间基线

原始依据为 `00-宝宝教学/点亮第一个LED.md:26–40,44–47,61–64,104–108`。运行 `sed -n '26,40p;44,47p;61,64p;104,108p' 00-宝宝教学/点亮第一个LED.md` 和 `git ls-files '*.ioc'`。CN3 的 SWDIO 7、SWCLK 9 与原厂表 4 对应。正文指定 PA0 外接 LED、CubeF1 1.8.6、延时 500 ms 和预期约 1 s 周期；提交中未列出受控的 .ioc。初学者可以按步骤生成工程，实际生成版本、ELF 和波形待补。第 13 行元数据仍写版本未知，见 F01。[ST UM1075 Rev 7，§4.2 表 4](https://community.st.com/ysqtg83639/attachments/ysqtg83639/mcu-boards-hardware-tools-forum/12729/2/%5BATT%5D10694.pdf#page=12)

### L02 · 两个源文件到链接失败定位

`01-基础知识/编译链接与启动流程.md:138–151` 给出两个源文件的切分位置、预期符号和失败阶段。逐行提取原例运行：

```sh
d=$(mktemp -d)
sed -n '142,144p' 01-基础知识/编译链接与启动流程.md > "$d/main.c"
sed -n '146p' 01-基础知识/编译链接与启动流程.md > "$d/scale.c"
(cd "$d" && cc -std=c11 -Wall -Wextra -c main.c scale.c && cc main.o scale.o -o example && ./example && cc main.o -o missing)
```

全量链接打印 `42`。只链接 main.o 退出 1，原始诊断为：

```text
/usr/bin/ld: main.o: in function `main':
main.c:(.text+0xa): undefined reference to `scale'
collect2: error: ld returned 1 exit status
```

本题在主机上可正反复现。此例也能作为 L09 缺失示例的现成输入。

### L03 · I2C 提速到上升时间预算

`02-进阶知识/通信协议.md:67–69` 连接开漏与第九时钟，`docs/problems/i2c-speedup-read-errors.md:53–74` 给出 30%–70% 的 RC 定义、假定电容与限制，算法在 `docs/problems/i2c_rise_time.py:22–27`。运行 `python3 docs/problems/i2c_rise_time.py --rp-kohm 4.7 --cb-pf 100`，退出 0，得到 **398.23 ns**；标准、快速、快速+的最大上拉依次为 11.802、3.541、1.416 kΩ。该输入在快速模式的 300 ns 上限之外。实际换阻前仍需核算灌电流下限及测量接收端波形。

### L04 · PCB 设计清单到工具动作

运行 `python3 -B assistant/assistant.py search 'PCB设计规范清单' --top 1` 命中 `ekb-doc-000040 / 核心概念`。`03-企业级项目全流程/PCB设计规范清单.md:15–16,41–57` 将主机证据限定在 C 示例。实际提取示例运行：

```sh
d=$(mktemp -d)
sed -n '48,54p' 03-企业级项目全流程/PCB设计规范清单.md | gcc -std=c11 -Wall -Wextra -Werror -x c - -o "$d/demo" && "$d/demo"
```

退出 0，仅打印四行 `review required`，对象依次为 board outline、DRC、BOM、fabrication files。没有读取板文件或运行 EDA。第 75–79 行延伸阅读可到其他文章，入口缺少从本清单直接执行一项检查的工程输入、命令和期望失败例，见 M03。

### L05 · 面试中的 ABI 结论到测量

`04-面试题库/C语言.md:60–66` 要求以目标工具链核对成员偏移。按该题的“一字节字段后接较宽整数”构造审计输入：

```sh
d=$(mktemp -d)
cc -std=c11 -x c -o "$d/layout" - <<'C'
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
struct T { uint8_t tag; uint32_t count; };
int main(void) { printf("size=%zu offset=%zu\n", sizeof(struct T), offsetof(struct T, count)); }
C
"$d/layout"
```

退出 0，`size=8 offset=4`。在本主机上可见成员间填充，题目给出的测法成立。换 ABI、编译选项或报文编码时需独立核验。

### L06 · I2C 无应答到波形分支

`05-问题速查/I2C无应答.md:47–49,81–83` 可到 `docs/diagnosis/i2c-nack-bus-hang.md:38–47`。原始输入 `docs/problems/i2c-waveform-synthetic.csv:1–4` 已标合成，判据见 `docs/problems/i2c-speedup-read-errors.md:76–86`。在 3.3 V 练习数据上，取 SCL 首次跨过 70% 的采样点，以 1.65 V 判读 SDA，仅解码地址和第九位：

```sh
python3 - <<'PY'
import collections, csv
groups = collections.defaultdict(list)
with open('docs/problems/i2c-waveform-synthetic.csv') as f:
    for row in csv.DictReader(line for line in f if not line.startswith('#')):
        groups[row['case']].append(row)
for name, rows in groups.items():
    bits = [int(float(b['sda_v']) >= 1.65) for a, b in zip(rows, rows[1:])
            if float(a['scl_v']) < 2.31 <= float(b['scl_v'])]
    print(name, ''.join(map(str, bits[:8])), bits[8])
PY
```

输出依次为 `normal 10100001 0`、`slow_rise 10100001 0`、`address_nack 10100001 1`。三组都是 0x50 读；慢沿组也有地址 ACK。第九位足以区分这三组的应答状态，定位供电、器件忙或时序根因仍需目标证据。

### L07 · 开源选型索引到本地实施入口

运行 `rg -n 'RT-Thread/rt-thread|zephyrproject-rtos/zephyr' 06-开源项目索引/RTOS项目.md` 及 `sed -n '20,24p' 02-进阶知识/FreeRTOS.md`。索引第 81、82 行给出各自上游，但两行的“本库对应文档”都指向 FreeRTOS，落点是 FreeRTOS 内核与 ISR 队列交接。第 70–76 行已经标明维护状态待核实。此处只能据此找到候选仓库；从选定候选到该内核 BSP 构建的链路中断，见 M04。

### L08 · 国产芯片迁移到工程约束

```sh
python3 -B assistant/assistant.py search '兆易GD32' --top 1
python3 -B assistant/assistant.py search 'GD32F103 迁移 Flash 等待周期 启动文件' --top 3
sed -n '12,16p;45,50p;69,91p' 07-国产芯片/兆易GD32.md
```

标题查询首位为 `ekb-doc-000094`；具体任务查询的前三位依次为 Flash 写入失败、整理版本差异与迁移风险、OTA 配置迁移与回滚主机模拟。手动打开 GD32 页后，第 49、71、75、91 行仍只有选型维度和应检查的等待周期，缺少具体订货号、频率/电压行和可比对的目标 map。没有据此判定任一型号的默认等待周期或勘误适用性，见 M05。

### L09 · Makefile 教程到首次构建

`08-工具链与调试/GCC与Makefile.md:45–49` 要求先运行示例并建议 `make -n`，实际提供的是假设的 main.c/foo.c。按文章所在目录试 `make -n -C 08-工具链与调试`，退出 2，原始诊断为 `make: *** No targets specified and no makefile found.  Stop.`。没有指定需切换的工程或目标；对照 L02，同类概念已有可运行原例。见 M06。

### L10 · NET-01 从状态机到接收端

`docs/problems/net01-offline-recovery.md:36–57` 给出输入和协议边界。原始对照在 `examples/net01/evidence/net01-before.txt:5–8,26`、`examples/net01/evidence/stage3-tests.txt:9–15`，验收在 `examples/net01/tests/net01_acceptance.c:126–137` 与 `examples/net01/tests/test_receiver.py:32–58`。

```sh
d=$(mktemp -d)
for v in before after; do
  gcc -std=c11 -Wall -Wextra -Werror -pedantic -O2 -Iexamples/net01/$v examples/net01/$v/node.c examples/net01/tests/net01_acceptance.c -o "$d/$v" || exit 2
  "$d/$v" > "$d/$v.log" 2>&1
  rc=$?
  rg 'after four:|NET-01 acceptance:' "$d/$v.log"
  echo "$v rc=$rc"
done
gcc -std=c11 -Wall -Wextra -Werror -pedantic -O2 -Iexamples/net01/after examples/net01/after/node.c examples/net01/tests/e2e_source.c -o "$d/e2e" && E2E_SOURCE="$d/e2e" python3 -B examples/net01/tests/test_receiver.py
```

旧版两组各 0/4，保留失败输出 `NET-01 acceptance: FAIL (11 failures)`，退出 1；新版两组各 4/4，`NET-01 acceptance: PASS (0 failures)`，退出 0。接收器两项测试通过，损坏注入后 3 条接收、1 条 CRC 失败，重复注入后接收 5 条、标 1 条可能重复并保留。证据止于进程内判别；相同采样值与重复发送仍不可区分。

### L11 · OTA 配置迁移到校准值读回

`projects/connected-gateway-device/ota-persistence.md:3–17` 指定工厂值 1000、实际校准值 1375 和四个注入点；读回与确认动作在 `projects/connected-gateway-device/ota_persistence.py:21–31,41–63,73–79`。运行 `python3 projects/connected-gateway-device/ota_persistence.py` 及 `python3 -B -m unittest discover -s projects/connected-gateway-device/tests -p 'test_*.py'`。确认前的三个时点全部从 old/v1 读到 1375，确认后从 new/v2 读到 1375；注入后仍启动但读到 1000，输出 `value oracle: FAIL detected`，三项测试通过。真实确认元数据撕裂、Flash 断电恢复待补，见 M07。

### L12 · 工具预算与检索验收的边界

三项全仓检查见上文。另运行 `python3 -B -m unittest discover -s tools/tests -p 'test_*.py'`（3 项通过），以及 `d=$(mktemp -d); PYTHONDONTWRITEBYTECODE=1 python3 eval/run_route_acceptance.py --output "$d/routes.md"`（退出 0，承诺路线 36/36 正确小节，CLI 3/3）。原始判定代码 `eval/run_route_acceptance.py:43–51,124–125` 比对前五条中的文档 ID 和小节；该成绩没有测量操作完成率。

```sh
python3 tools/uart_buffer_budget.py --baud 110000 --data-bits 9 --parity none --stop-bits 1 --blackout-ms 1 --writable 10
python3 -c "import struct; n=110000//11//1000; print(n, n*struct.calcsize('<H'))"
```

首条输出 `capacity lower bound = 10 writable bytes; available = 10; sufficient for model`。第二条在同一条件下给出 `10 20`（帧、以半字存放所需的字节）。算法及测试位置、原厂接收接口与修复判据见 H01。

## PCB 第三步产品板核对

### P1 · 先认工程，再数报告

`docs/pcb-endpoint-and-reference-scope.md:7,15,19–25` 将工程和逐项清单指向业务仓库，另记某轮部分布线后未连接由 4 降到 3。执行以下盘点，三个 step3 目录均无受控路径，文本模式检索无匹配（git grep 退出 1）。J3 压缩包列出的是 Jetson 参考工程；归档清单的两个 SHA-256 均校验 OK。

```sh
git ls-tree -r --name-only 046cc76 -- evidence/step3-pcie-source-audit-20261203 evidence/step3-controls-rules-20261203 evidence/step3-closure-audit-20261203
git grep -n -I -E 'DRC.{0,15}27([^0-9]|$)|ERC.{0,15}172([^0-9]|$)|27[^0-9]{1,8}1[^0-9]{1,8}172' 046cc76 -- '*.md' '*.txt' '*.log'
sha256sum -c evidence/pcb-engineering-20261203/SHA256SUMS
tar -tzf evidence/pcb-engineering-20261203/j3/jetson-modified-project.tar.gz
git ls-tree -r --name-only 046cc76 | rg '\.json$' | while IFS= read -r f; do
  jq -c --arg f "$f" 'objects | select(has("unconnected_items") or has("sheets") or has("violations")) | [$f,.source,.kicad_version,([.violations[]? | select(.severity=="error")]|length),([.violations[]? | select(.severity=="warning")]|length),(.unconnected_items|length),has("sheets")]' "$f"
done
```

在受控 JSON 中识别到 9 份上述结构的报告，都是 DRC。第二步 J2 为 62 error、293 warning、91 未连接；J3 为 6 error、246 warning、0 未连接；教学 gap 为 0 error、2 warning、1 未连接。对象分别见 `evidence/pcb-engineering-20261203/j2/isolate-drc.json:27–31`、`evidence/pcb-engineering-20261203/j3/delivered-final-drc.json:27–31,52–167`、`evidence/reference-chain-20261203/gap-drc.json:33–60`。J3 摘要还记有 ERC 0 error、1751 warning（`evidence/pcb-engineering-20261203/j3/README.md:77`），仅为第二步文字记录。

| 第三步审计输入 | 同板、同快照核对结果 | 缺少的原始证据 |
| --- | --- | --- |
| DRC 27 | **待补证据**。没有对应产品板的报告；27 的严重度与排除口径未知。 | 板/规则哈希、KiCad 版次、重填参数、DRC 明细及 error/warning/exclusion 分项 |
| 未连接 1 | **待补证据**。gap 与 disconnected 试件都有 1，工程标识均不符；第三步文档中的 4→3 是另一轮。 | 同一产品板 DRC 的 unconnected_items、网络、两端对象标识 |
| ERC 172 | **待补证据**。未找到可对应第三步原理图与统计口径的 ERC 报告。 | 同版原理图、库表、ERC 原始逐项报告，各严重度及排除项 |

三数共用一项工程证据缺口 H03。此提交足以区分试件和第二步归档，不足以据此判断第三步可投板。

### P2 · 分段参考铜负例与重放脚本

`evidence/reference-chain-20261203/README.md:5–15` 列出各试件的期望返回；`evidence/reference-chain-20261203/results.txt:7–9,23–25,31–33,39–45` 为归档原始结果。以下只在临时副本运行（脚本会写入 results.txt 和 gap-drc.json）。本机 `/tmp/AppDir/bin/kicad-cli version` 和该目录 python3.11 的 pcbnew 均为 10.0.8，系统 PATH 中另有 KiCad 9.0.2。

```sh
d=$(mktemp -d)
git archive 046cc76 examples/pcb-reference-lab evidence/reference-chain-20261203 | tar -x -C "$d"
(cd "$d" && bash evidence/reference-chain-20261203/run.sh)
echo "runner=$?"
rg -A2 '^(split30 after|complete after|gap after|branch after|gap DRC)' "$d/evidence/reference-chain-20261203/results.txt"
# 审计反例：保留用例名，将缺铜输入替换为已知完整铜面的试件
cp "$d/evidence/reference-chain-20261203/complete.kicad_pcb" "$d/evidence/reference-chain-20261203/split30.kicad_pcb"
(cd "$d" && bash evidence/reference-chain-20261203/run.sh)
echo "runner=$?"
rg -A2 '^split30 after' "$d/evidence/reference-chain-20261203/results.txt"
```

原始重放中，split30 与 split24 缺铜各 1.400 mm²，范围 x=35…39 mm，退出 1；complete 为 0，gap、branch 为 2（未知）；gap 的 DRC 报 `Found 2 violations`、`Found 1 unconnected items`，退出 5。变异后 split30 的实际诊断改为 `PASS 受检走线投影全部有参考铜，缺铜面积 0 mm²`，退出 0。两次外层均为 `runner=0`。几何检查器识别了输入差异，外层记录脚本没有判定指定的负例是否仍然成立。见 H02。

### P3 · 参考板规则来源与多铜区的停止条件

原始规则 `evidence/reference-chain-20261203/real-rule.json:9–14,16–22` 的执行参数为端点各排除 0.1 mm，来源说明却写 2.0 mm。J3 选段及 12 个候选铜区见同目录 `README.md:19`，归档未知结果见 `real-output.txt:3–4`。

```sh
d=$(mktemp -d)
tar -xzf evidence/pcb-engineering-20261203/j3/jetson-modified-project.tar.gz -C "$d"
sha256sum "$d/jetson-modified-project/jetson-orin-baseboard.kicad_pcb"
rg -n 'pad_end_exclusion_mm|fixture_parameter_origin' evidence/reference-chain-20261203/real-rule.json
/tmp/AppDir/bin/python3.11 examples/pcb-reference-lab/check_reference.py "$d/jetson-modified-project/jetson-orin-baseboard.kicad_pcb" --rule evidence/reference-chain-20261203/real-rule.json
```

板哈希 `ab493f0cdee6d82049a39461fb06b983105c14a6ec0004c1db24afa465b7b806` 与归档一致。复跑退出 2，原始诊断为 `当前输入无法按本试件判定：需要规则指定的唯一 In1.Cu 参考覆铜`。脚本在 `examples/pcb-reference-lab/check_reference.py:43–52` 先检查铜区再读排除长度；该参数矛盾没有造成此次返回 2。见 M08。

## 优先问题分类与建议

严重度按对决策的影响评定。高表示可把不够的容量、失效的负例或缺证的产品快照带入工程放行；中表示可阻断复现、审查或汇总；低表示正文仍可使用但元数据或历史表述易混。编号唯一，L/P 编号指向上方包含命令和实得输出的抽查。

| 分类 | 编号 · 严重度 | 文件与行号、证据及复现方式 | 建议修复与复验 |
| --- | --- | --- | --- |
| 错误或过时结论 · 单位 | H01 · 高 | `tools/uart_buffer_budget.py:20,35–45` 接受 9 位，把 baud/帧位数直接标为 bytes/s；`docs/decisions/uart-buffer-budget.md:3–11` 用可写字节做决策。跑 L12 的 9N1 命令得到“10 B 足够”；以每帧 1 个 uint16 保存时需要 20 B。现有 `tools/tests/test_decision_tools.py:14–25` 只覆盖 8、7 数据位。ST F1 HAL v1.1.10 的 HAL_UART_Receive_DMA 对 9 位无校验把 Size 定义为 u16 元素数。[原厂接收接口说明](https://github.com/STMicroelectronics/stm32f1xx-hal-driver/blob/v1.1.10/Src/stm32f1xx_hal_uart.c#L1330-L1341) | 分开输出线上帧数、FIFO 条目与内存字节；让调用者指定存储宽度，或对无法表示的组合拒绝给出字节结论。半字保存时复验 10 B 不足、20 B 满足该模型，保留 8N1 原例。 |
| 错误或过时结论 · 规则参数 | M08 · 中 | `evidence/reference-chain-20261203/real-rule.json:14,22` 对同一文件给出 0.1/2.0 mm，P3 可复现。J3 所选直段仅 2.15 mm，每端照抄 2 mm 会使内部受检区为空。 | 标明 0.1 mm 的案例选择依据和适用选段，将教学试件 2 mm 单独标识。复验参数一致性和“空受检区”反例；多铜区继续返回未知。 |
| 错误或过时结论 · 历史状态 | F02 · 低 | `docs/deep/pcb-reference-continuity.md:3,13–16,32,38` 前部仍说单段、预测未验证，后部已有复跑及增强证据。运行 `sed -n '3p;13,16p;32p;38p' docs/deep/pcb-reference-continuity.md` 并对照 P2 的 split30。 | 将旧表明确标为历史快照，在现行摘要列明支持的直线链、未知条件、归档版本和证据位置。 |
| 概念讲清但做不出 · 构建输入 | M06 · 中 | `08-工具链与调试/GCC与Makefile.md:45–49` 的“运行下面示例”没有 Makefile 和两个源文件。L09 的 dry-run 退出 2。 | 指到一套具名的最小工程，或复用 L02 两个源文件给出 Makefile；检查 dry-run、正常输出和故意漏链接目标后的原错。 |
| 概念讲清但做不出 · 索引落点 | M04 · 中 | `06-开源项目索引/RTOS项目.md:76–82` 与 `02-进阶知识/FreeRTOS.md:20–24`，L07 的两行均跳到另一内核的材料，当前表无法指导构建这两个候选的 BSP。 | 分别补一个固定版本的官方 BSP/示例、工具版本和预期构建结果；本地仅有通用背景时标明用途。 |
| 概念讲清但做不出 · 版本前提 | F01 · 低 | `00-宝宝教学/点亮第一个LED.md:13–16,27,44–47`，L01 可见正文给出了明确的软件包基线，元数据却无法据此筛选版本，链接还指向 F1 包 master。 | 区分教程指定版本与已实测版本；链接到对应发布标签，补生成配置和编译日志后再更新验证状态。 |
| Agent 找得到却做不出工程 · 验收动作 | H02 · 高 | `evidence/reference-chain-20261203/run.sh:7–19` 记录各子命令返回码，最后一次 printf 成功即结束。P2 在临时副本令指定负例从 FAIL 变 PASS，外层仍退出 0；当作自动验收会漏掉该回归。 | 保留原始日志，另对照各用例约定的脚本/DRC 返回码与关键数值，不符即让整组失败。可复用 `evidence/pcb-engineering-20261203/replay/replay.py:53–70` 的逐例判定。 |
| Agent 找得到却做不出工程 · 工具动作 | M03 · 中 | `03-企业级项目全流程/PCB设计规范清单.md:41–57,75–79`，L04 实际命中正确条目，示例读入工程数为零。原文已声明范围，缺口是从清单走到一次真实 CAD 规则检查。 | 把一项清单要求接到现有 P2 试件、规则、可运行命令及失败对象；面向产品时另外要求产品自己的约束来源与报告。 |
| Agent 找得到却做不出工程 · 型号与勘误 | M05 · 中 | `07-国产芯片/兆易GD32.md:13–16,47–49,69–75,89–91`；L08 的标题查询能找到，但系列名不足以判给定频率、电压和修订下的 Flash 等待周期。 | 选一个完整料号，附手册版本/页表、适用勘误或待核状态、启动配置、链接脚本与 map 对照；加近似型号不适用反例。 |
| 关键主题覆盖缺口 · 产品板签核 | H03 · 高 | `docs/pcb-endpoint-and-reference-scope.md:7,15,19–25` 与 `evidence/pcb-engineering-20261203/README.md:5–9`，P1 的工程目录盘点、报告计数、归档成员均无法把 27/1/172 绑定到同一产品快照。 | 取得授权后归档第三步工程/规则/库的版本与摘要、命令、退出码、原始 DRC/ERC 和各对象明细；按 P1 三项分别复算。拿不到时保留待补证据。 |
| 关键主题覆盖缺口 · 全仓领域统计 | M01 · 中 | `eval/count_coverage.py:29–37` 只从矩阵取至 179 并人工补到 189 及诊断条目；`docs/id-registry.md:220–230` 已登记后续 11 篇。复现为指定命令二及其完整 traceback。 | 建立可维护的主属来源，逐篇核定 190–200；保留重复/缺映射时报错，再核主属总数等于已纳入的知识实体数。 |
| 关键主题覆盖缺口 · 验证层级统计 | M02 · 中 | `docs/problems/net01-offline-recovery.md:2,14–16` 的 ID 与 `docs/id-registry.md:230` 一致，但 host-tested 不在 `docs/knowledge-model.md:64,80` 与 `eval/count_verification_levels.py:9,27–31` 的四值集合内。复现为指定命令三；L10 的主机证据可单独复跑。 | 在模型和条目间统一层级：沿用现有主机编译等级并保留接收端证据说明，或明确定义新等级并同步所有消费者；复验该命令能完整打印总计。 |
| 关键主题覆盖缺口 · OTA 断电 | M07 · 中 | `projects/connected-gateway-device/ota-persistence.md:3–17`、`ota_persistence.py:34–63`（同目录），L11 覆盖四个进程检查点和数据读回，确认字节写入中的断电、真实 Flash 及目标 bootloader 仍待验证。 | 选定目标与分区，按擦写/确认点记录断电位置、实际启动槽、校准值和原始日志，覆盖确认写入撕裂；继续把现有测试用作主机回归。 |

## Sol 首批修复建议

仅列影响工程取值或放行的 **3 项**；三项指定检查中的统计失败另按 M01、M02 跟踪。

1. **H01，修正串口接收容量单位。** 用 L12 保留不足与刚好足够两个边界，避免按 10 B 为 10 个半字分配缓冲。
2. **H02，让参考铜重放能判定负例失效。** 以 P2 的单一输入变更验收：原始组通过，替换组整组返回非零，并保留失败用例的实际值。
3. **H03，补第三步产品板同版报告。** 分别追到 DRC 27、未连接 1、ERC 172 的原始对象和统计口径，再决定是否关闭问题；缺证时维持开放。
