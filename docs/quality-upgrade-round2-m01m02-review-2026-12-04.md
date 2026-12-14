# M01/M02 数字口径独立复核

| 记录项 | 值 |
| --- | --- |
| 请求模型 | gpt-6.2-astra |
| 推理档 | high |
| 输入提交 | `cec5f5a`（`cec5f5a17834810b8ba51ce4e18b296a7f137b31`） |
| 产物路径 | `docs/quality-upgrade-round2-m01m02-review-2026-12-04.md` |
| 日期 | 2026-12-04 |

五项均通过。复核对象是上述提交之上的未提交修复工作区。登记表共有 **224 个唯一 ID**。M01 主领域和 M02 验证层级均以其中的 **206 个知识条目**为分母。两项统计逐组吻合，NET-01 的主机证据可复现。[修复记录](quality-upgrade-round2-m01m02-2026-12-04.md)

## 1. 统计脚本运行结果（通过）

在仓库根目录运行，Python 3.13.5。以下分别列出两个进程的完整输出。

`python3 eval/count_coverage.py` 退出码 **0**，stderr 为空。stdout 原文如下。

```text
知识文档： 206 （doc 200 fault 6 ）
知识文档验证状态： {'主机测试及接收端验证，未实板': 1, '待复核': 205}
全部实体验证状态： {'主机测试及接收端验证，未实板': 1, '待复核': 211}
D01 9
D02 9
D03 16
D04 32
D05 15
D06 28
D07 16
D08 8
D09 13
D10 8
D11 40
D12 4
D13 4
D14 4
领域合计： 206
深度文档： 10
诊断路径： 6
tools 脚本： 7
Skill 脚本： 13
Skill： 0
工作流： 6
项目： 4
```

`python3 eval/count_verification_levels.py` 退出码 **0**，stderr 为空。stdout 原文如下。

```text
host-compiled: 47
simulated: 12
source-listed: 56
pending: 91
合计: 206
```

## 2. 登记表、主领域和验证层级独立复算（通过）

用 grep 提取登记表的全部 ID，再筛出 doc 和 fault。前 123 篇按矩阵中的粗体主属取值，其余行直接取主领域列。用 find 查找 Markdown 文件，从首部字段读取 ID、层级和实际路径。排序时保留重复行，逐行核对矩阵 ID，再以 ID 和路径双重核对文件来源。复算不调用两个计数脚本。下列 Bash 命令在仓库根目录运行，中间清单写入临时目录。

```bash
t=$(mktemp -d)
set -euo pipefail
export LC_ALL=C
grep '^| ekb-' docs/id-registry.md | cut -d'|' -f2 | tr -d ' ' | sort > "$t/all"
grep -E '^ekb-(doc|fault)-' "$t/all" > "$t/ids"
grep -E '^\| ekb-(doc|fault)-' docs/id-registry.md |
  awk -F' \\| ' '{print substr($1,3) "\t" $2}' | sort > "$t/registered"

grep -E '^\| ekb-(doc|fault)-' docs/coverage-matrix.md |
  awk -F' \\| ' '{print substr($1,3) "\t" $3}' |
  sed -E 's/ \|$//; s/\t.*\*\*(D[0-9]{2})\*\*.*/\t\1/' | sort > "$t/domain"

find . -name .git -prune -o -path './eval/holdout' -prune -o \
  -path './eval/holdout-v2' -prune -o -type f -name '*.md' -exec awk '
  FNR == 1 { header = ($0 == "---"); id = level = ""; next }
  header && $0 == "---" {
    if (id ~ /^ekb-(doc|fault)-/) print id "\t" substr(FILENAME,3) "\t" level
    header = 0
  }
  header && /^(id|verification_level):/ {
    value = $2; gsub(/["\047]/, "", value)
    if ($1 == "id:") id = value; else level = value
  }' {} + | sort > "$t/header"

printf '登记 ID 总数 '; wc -l < "$t/all"
cut -d- -f2 "$t/all" | uniq -c
printf '重复登记 ID 数 '; uniq -d "$t/all" | wc -l
printf '知识条目数 '; wc -l < "$t/ids"
diff -u "$t/ids" <(cut -f1 "$t/domain")
echo "登记 ID 与矩阵 ID 的 diff 退出码 $?"
diff -u "$t/registered" <(cut -f1,2 "$t/header")
echo "登记 ID、路径与文件头来源的 diff 退出码 $?"
cut -f2 "$t/domain" | sort | uniq -c
cut -f3 "$t/header" | sort | uniq -c
```

原始输出如下，退出码 **0**，stderr 为空。

```text
登记 ID 总数 224
    200 doc
      6 fault
     12 skill
      6 workflow
重复登记 ID 数 0
知识条目数 206
登记 ID 与矩阵 ID 的 diff 退出码 0
登记 ID、路径与文件头来源的 diff 退出码 0
      9 D01
      9 D02
     16 D03
     32 D04
     15 D05
     28 D06
     16 D07
      8 D08
     13 D09
      8 D10
     40 D11
      4 D12
      4 D13
      4 D14
     47 host-compiled
     91 pending
     12 simulated
     56 source-listed
```

另外将两份独立频数表与第 1 项保存的 stdout 逐行比较。两次 diff 均无差异输出。

```bash
diff -u <(cut -f2 "$t/domain" | sort | uniq -c | awk '{print $2, $1}') \
        <(grep -E '^D[0-9]{2} ' "$t/coverage.out")
echo "主领域逐项 diff 退出码 $?"
diff -u <(cut -f3 "$t/header" | sort | uniq -c | awk '{print $2 ": " $1}') \
        <(grep -E '^[a-z-]+: ' "$t/levels.out" | sort)
echo "验证层级逐项 diff 退出码 $?"
```

```text
主领域逐项 diff 退出码 0
验证层级逐项 diff 退出码 0
```

主领域共 14 组，合计 206。验证层级分别为 host-compiled 47、simulated 12、source-listed 56、pending 91，四组之和为 206，与要求逐项一致。登记表其余 18 个 ID 为 12 个 Skill 和 6 个工作流。覆盖脚本另列的“Skill：0”按 Markdown 文件头实体 ID 计数，与登记表 Skill 行数口径不同。

## 3. NET-01 的 host-compiled 归类（通过）

登记表第 230 行的 `ekb-doc-000200` 对应 NET-01，条目第 14–16 行给出来源、层级和验证范围。知识模型第 80 行要求有明确的主机 GCC 编译与运行记录。[登记表](id-registry.md) · [NET-01 条目](problems/net01-offline-recovery.md) · [层级判定规则](knowledge-model.md#验证证据层级判定)

历史验收日志第 2、9、14–15、20–21、24–25 行摘录如下，依次给出环境、编译并执行的命令、两组样本的结果和实际退出码。[stage3-tests.txt](../examples/net01/evidence/stage3-tests.txt)

```text
environment: Linux x86_64; GCC 14.2.0; Python 3.13.5; C host state machine + Python receiver
command: gcc -std=c11 -Wall -Wextra -Werror -pedantic -O2 -Isrc src/node.c tests/net01_acceptance.c -o /tmp/net01_acceptance && /tmp/net01_acceptance
requested after four: frames=4/4 valid_ordered=4/4 queue=0 dropped=0
requested fifth: len=0 queue=0 dropped=0
alternate after four: frames=4/4 valid_ordered=4/4 queue=0 dropped=0
alternate fifth: len=0 queue=0 dropped=0
NET-01 acceptance: PASS (0 failures)
exit=0
```

本次另用条目附带的修复版源码重新编译、运行并比对完整输出。以下三步均退出 **0**，diff 输出为空。[修复版原始输出](../examples/net01/evidence/net01-after.txt)

```bash
gcc -std=c11 -Wall -Wextra -Werror -pedantic -O2 -Iexamples/net01/after examples/net01/after/node.c examples/net01/tests/net01_acceptance.c -o "$t/net01"
"$t/net01" > "$t/net.out"
diff -u examples/net01/evidence/net01-after.txt "$t/net.out"
```

两组样本各按序排空 4/4 帧，第五次均无输出。该证据满足 host-compiled 的主机编译与运行条件。历史日志第 26–49 行另有 Python 接收端验证。条目保留了目标板和无线链路尚未验证的范围。

## 4. 补齐的主领域映射（通过，11/11）

逐篇对照矩阵第 427–437 行与正文，按文档主要解决的问题判定。下表的编号均带前缀 `ekb-doc-`，摘录来自各篇正文。[补充主领域矩阵](coverage-matrix.md#附录全量统计的补充主领域)

| ID | 矩阵主领域 | 正文原文摘录及位置 | 判定依据 |
| --- | --- | --- | --- |
| 000190 | D06 外设总线与通信 | “提速后采样窗口缩短” · [I2C 提速，第 51 行](problems/i2c-speedup-read-errors.md) | 用上升时间和采样窗口判断 I2C 事务读错，符合 D06。 |
| 000191 | D03 编译链接与工具链 | “`_sidata = LOADADDR(.data)` 指向初值源” · [全局初始化，第 48 行](problems/global-init-before-main.md) | 正文按链接符号追踪复位后的复制与清零，符合 D03。 |
| 000192 | D06 外设总线与通信 | “线缆/电平 → UART FIFO（或接收寄存器）→ ISR/DMA → 环形缓冲 → 解析 → 应用队列” · [串口接收，第 36 行](problems/uart-layer-loss.md) | 逐层比较接收计数来定位 UART 丢失，符合 D06。 |
| 000193 | D04 处理器架构与芯片平台 | “确认对应部分完成后，按平台要求屏障和 invalidate/同步，再交给 CPU 读取” · [DMA 旧数据，第 53 行](problems/dma-cache-stale-data.md) | 判断依据是处理器缓存一致性和 DMA 缓冲所有权，符合 D04。 |
| 000194 | D07 系统软件与操作系统 | “继承开时 L 的有效优先级升至 3” · [RTOS 优先级反转，第 41 行](problems/rtos-priority-inversion.md) | 对比互斥锁优先级继承开关下的任务调度，符合 D07。 |
| 000195 | D07 系统软件与操作系统 | “设备树 compatible → 驱动 probe → devtmpfs/udev 节点” · [Linux 设备节点，第 37 行](problems/linux-driver-no-dev-node.md) | 排查内核驱动匹配、绑定及节点创建，符合 D07。 |
| 000196 | D06 外设总线与通信 | “倒查协议错误、TCP 连接和队列、地址与租约、物理链路” · [联网发送失败，第 41 行](problems/network-disconnect-send-fail.md) | 按通信协议层定位发送失败，符合 D06。 |
| 000197 | D09 质量与可靠性 | “理想续航 h = 电池容量 mAh / 平均电流 mA” · [待机电流，第 43 行](problems/battery-standby-current.md) | 用状态电流与时长计算功耗预算，符合 D09。 |
| 000198 | D11 工程协作与生产 | “以板号连接制造记录、固件构建和现场条件” · [现场追溯，第 38 行](problems/production-intermittent-fault.md) | 以制造批次、构建和故障样本做量产追溯，符合 D11。 |
| 000199 | D04 处理器架构与芯片平台 | “核对完整范围落在非缓存且该 DMA 可访问区” · [STM32F7 缓冲区，第 52 行](problems/zephyr-stm32-uart-dma-nocache.md) | Zephyr 与 UART 提供故障背景，实际判据是芯片上的 RAM 映射、DMA 可达性和缓存属性，符合 D04。 |
| 000200 | D06 外设总线与通信 | “链路就绪且输出缓冲足够就发送一个队首” · [NET-01，第 32 行](problems/net01-offline-recovery.md) | 状态机控制链路恢复后的应用层补发，验收观察帧顺序及接收行为，符合 D06。 |

## 5. eval 与 tools/tests 回归（通过）

两组测试均在仓库根目录执行，设置 `PYTHONDONTWRITEBYTECODE=1` 使测试子进程也跳过字节码写入。两组 stdout 均为空，以下为各自完整 stderr。

`python3 -B -m unittest discover -s eval -p 'test_*.py' -v` 退出码 **0**，7/7 通过。

```text
test_coverage_rejects_invalid_mappings (test_knowledge_counts.KnowledgeCountTest.test_coverage_rejects_invalid_mappings) ... ok
test_current_counters_cover_every_registered_knowledge_entity (test_knowledge_counts.KnowledgeCountTest.test_current_counters_cover_every_registered_knowledge_entity) ... ok
test_verification_accepts_compiled_evidence_and_rejects_unknown_level (test_knowledge_counts.KnowledgeCountTest.test_verification_accepts_compiled_evidence_and_rejects_unknown_level) ... ok
test_all_wrong_document_ids_fail (test_route_acceptance.RouteAcceptanceTest.test_all_wrong_document_ids_fail) ... ok
test_failed_cli_assertion_still_fails (test_route_acceptance.RouteAcceptanceTest.test_failed_cli_assertion_still_fails) ... ok
test_no_results_and_wrong_document_are_misses (test_route_acceptance.RouteAcceptanceTest.test_no_results_and_wrong_document_are_misses) ... ok
test_wrong_section_fails_and_exploratory_does_not (test_route_acceptance.RouteAcceptanceTest.test_wrong_section_fails_and_exploratory_does_not) ... ok

----------------------------------------------------------------------
Ran 7 tests in 12.086s

OK
```

`python3 -B -m unittest discover -s tools/tests -p 'test_*.py' -v` 退出码 **0**，6/6 通过。

```text
test_baseline (test_decision_tools.BudgetTest.test_baseline) ... ok
test_flow_and_frame (test_decision_tools.BudgetTest.test_flow_and_frame) ... ok
test_nine_bit_flow_with_explicit_storage_width (test_decision_tools.BudgetTest.test_nine_bit_flow_with_explicit_storage_width) ... ok
test_nine_bit_halfword_capacity (test_decision_tools.BudgetTest.test_nine_bit_halfword_capacity) ... ok
test_nine_bit_invalid_storage_inputs (test_decision_tools.BudgetTest.test_nine_bit_invalid_storage_inputs) ... ok
test_equal_strata_but_overall_increase (test_decision_tools.RepairTest.test_equal_strata_but_overall_increase) ... ok

----------------------------------------------------------------------
Ran 6 tests in 0.149s

OK
```
