# 全仓质量升级 · 第二轮覆盖记录

| 记录项 | 值 |
| --- | --- |
| 请求模型 | gpt-6.2-sol |
| 请求推理档 | high（跨文件） |
| 输入提交 | `2e2b06c`（`2e2b06c6ec651d2e244792e2f2ef7ebbec5ce0ec`） |
| 产物路径 | `docs/quality-upgrade-round2-coverage-2026-12-04.md`、`evidence/quality-upgrade-round2-coverage-20261204/` |
| 日期 | 2026-12-04（任务指定的记录日期） |

## 所选领域与缺口大小

**D12 行业应用入口，抽查 `ekb-doc-000168` 工业控制应用入口。** 在输入提交的归档副本运行 `python3 eval/count_coverage.py`，退出 0。脚本第 26–49 行按矩阵统计每个登记文档或诊断路径的唯一主领域。全仓 14 域、206 个知识实体，其中 200 篇文档和 6 条诊断路径。D12、D13、D14 各 4 个（各占 1.94%），并列最少。下一档 D08、D10 各 8 个，相差 4 个。篇数用于识别稀疏领域，成熟度和首轮实际抽查用于比较证据缺口。 [覆盖原始输出](../evidence/quality-upgrade-round2-coverage-20261204/coverage.log)

| 并列最少的领域 | 当前成熟度 | 首轮及矩阵证据 |
| --- | --- | --- |
| D12 行业应用入口 | M2 | 4 篇主属、0 条主属诊断路径、0 条首轮行业应用实跑链路。4 篇覆盖工业、汽车、医疗、能源与消费五类入口，具体产品场景与规范适用性仍待补。 |
| D13 物联网、边缘计算与嵌入式 AI | M3 | 矩阵已有网关 MQTT 主机任务。首轮 L10 有离线补发与接收端复跑。 |
| D14 安全与容错 | M2 | 矩阵已有回滚模型与设计评审支撑。首轮 L11 实跑了相关的 OTA 恢复与校准值保留，签名、真实 Flash 及安全验证待补。 |

评级依据为矩阵第 78–97 行，主属映射见第 363–366、376–383、438–443 行。首轮覆盖清单第 18–34 行中，企业级流程仅抽查 L04 的 PCB 清单；L10、L11 正文见第 171–191 行。D12 与 D14 同为 M2，D12 在输入提交中没有矩阵所列的行业任务执行证据，也没有首轮相邻的实跑链路，因此选 D12。 [覆盖矩阵](coverage-matrix.md#阶段-3-成熟度重评当前) [首轮审计](quality-upgrade-round1-audit-2026-12-04.md#覆盖清单)

## 代表性链路

| 步骤 | 文件行号与依据 | 工具与原始结果 |
| --- | --- | --- |
| 1. 定位真实条目 | `docs/id-registry.md:174`、`docs/coverage-matrix.md:363` 登记 `ekb-doc-000168`。条目的第 62–77、108–111、159–179 行给出低压液位场景、通信超时、数据过期、故障恢复及 Modbus 后续入口。 | `python3 -B assistant/assistant.py search '工业控制应用入口' --top 1`，退出 0，首条命中该 ID。入口见 `assistant/assistant.py:602–607,623–624`。 [检索输出](../evidence/quality-upgrade-round2-coverage-20261204/lookup.log) [输入提交原文摘录](../evidence/quality-upgrade-round2-coverage-20261204/input-excerpts.log) |
| 2. 核对原始依据 | 条目第 14、34–40、183–185 行引用 IEC。仅核对 IEC TR 63069:2019 和 IEC 62443-4-1:2018 的官方公开范围。通信字节依据条目第 179 行所链的 `02-进阶知识/Modbus工业协议端到端实践.md:50–62,118–125`，再回到 Modbus 应用协议 V1.1b3 第 15 页 §6.3 及串行线指南 V1.02 第 14–15 页 §2.5.1.2、附录 B 第 39–41 页。 | FC03 的正常响应含功能码、字节数和寄存器值。单个寄存器以高字节在前编码，RTU CRC 则低字节在前。正常 FC03 响应格式没有独立的采样时间字段。脚本按官方 CRC 算例及仓内读请求各复算一次。 [IEC TR 63069](https://webstore.iec.ch/en/publication/31421) [IEC 62443-4-1](https://webstore.iec.ch/en/publication/33615) [Modbus 应用协议 §6.3](https://www.modbus.org/file/secure/modbusprotocolspecification.pdf#page=15) [Modbus 串行指南附录 B](https://www.modbus.org/file/secure/modbusoverserial.pdf#page=39) |
| 3. 固定输入和判据 | 证据目录 `replay.py:9–30,33–64` 包含模拟时钟、固定十六进制帧和九个预期。复用 `skills/review-protocol-boundaries/protocol.py:7–13` 的 CRC 函数。 | 站号 1，FC03 只读地址 0 的一个保持寄存器。两轮的 CRC 向量均为 `02 07 → 41 12`，条目请求 `01 03 00 00 00 01` 的 CRC 为 `84 0A`。试件约定寄存器单位为 cm。通信中断按距最后一帧有效响应 ≥ 200 ms 判定，样本过期按样本年龄 ≥ 250 ms 判定，液位 > 80 cm 显示高位报警。 |
| 4. 复现误判 | `replay.py:67–85,88–101` 中的 `--receive-time-only` 用收帧时间作为采样时间，对应输入条目第 165–168 行对“更新时间”的一种实现。 | `python3 -B "$evidence_dir/replay.py" --receive-time-only`，退出 1，6/9 通过。250 ms 的缓存帧和 260 ms 缺少采样时间的帧都显示 `NORMAL`，459 ms 的坏 CRC 帧虽被拒绝，显示仍沿用错误的 `NORMAL`。 [反例原始输出](../evidence/quality-upgrade-round2-coverage-20261204/before.log) |
| 5. 修正并复跑 | `03-企业级项目全流程/工业控制应用入口.md:16,165–168,186` 补写判据与证据等级。模型独立记录收帧和采样时间，按 `replay.py:57–77` 判定。 | `python3 -B "$evidence_dir/replay.py"`，退出 0，9/9 通过。 [复跑原始输出](../evidence/quality-upgrade-round2-coverage-20261204/after.log) |

### 复跑结果

| 模拟时刻 | 回放观察 |
| --- | --- |
| 10、209、210 ms | 10 ms 收到 42 cm 的有效样本；209 ms 时距上次收帧 199 ms，仍显示正常；210 ms 达到 200 ms，报告通信中断。 |
| 250、260 ms | 恢复收帧后，250 ms 时的 42 cm 仍来自 0 ms 采样，显示过期。260 ms 同一帧缺少采样时间，显示新鲜度未知。 |
| 459、460 ms | 错误 CRC 被拒绝，最后有效收帧时间仍为 260 ms。460 ms 达到通信超时。 |
| 470、480 ms | 470 ms 收到同为 42 cm 的新样本（465 ms 采样），恢复正常显示。480 ms 收到新采样的 85 cm，触发高位报警。 |

### 复现命令

在仓库根目录用 Bash 运行。归档副本固定检索和统计输入；两次重放均从当前工作区运行，使用同一组试件。输出重定向保留了命令原始内容。

```bash
evidence_dir="$PWD/evidence/quality-upgrade-round2-coverage-20261204"
audit_base=$(mktemp -d)
git archive 2e2b06c | tar -x -C "$audit_base"

(cd "$audit_base" && python3 eval/count_coverage.py) > "$evidence_dir/coverage.log" 2>&1
(cd "$audit_base" && python3 -B assistant/assistant.py search '工业控制应用入口' --top 1) \
  > "$evidence_dir/lookup.log" 2>&1
(
  cd "$audit_base"
  nl -ba '03-企业级项目全流程/工业控制应用入口.md' | sed -n '62,77p;108,111p;159,179p;183,186p'
  nl -ba '02-进阶知识/Modbus工业协议端到端实践.md' | sed -n '50,62p;118,125p'
) > "$evidence_dir/input-excerpts.log" 2>&1
(git rev-parse HEAD && uname -sm && python3 --version) > "$evidence_dir/environment.log" 2>&1

# 反例预期退出 1，复跑预期退出 0。
before_exit=0
python3 -B "$evidence_dir/replay.py" --receive-time-only > "$evidence_dir/before.log" 2>&1 || before_exit=$?
test "$before_exit" -eq 1
python3 -B "$evidence_dir/replay.py" > "$evidence_dir/after.log" 2>&1
python3 tools/check_links.py > "$evidence_dir/link-check.log" 2>&1
git diff --check
```

## 发现与处置

输入条目要求识别通信中断和恢复，但“更新时间”未区分收帧与采样。若上位机收到 CRC 正确的帧便清除过期状态，缓存液位可能被误用于正常显示。修订明确记录两个时刻，要求在恢复显示前核实采样有效性及新鲜度，并加入缓存响应和同值新样本两个判别分支。首轮清单第 23 行追加局部覆盖状态。 [工业控制条目](../03-企业级项目全流程/工业控制应用入口.md#场景分析低压液位演示) [首轮覆盖清单](quality-upgrade-round1-audit-2026-12-04.md#覆盖清单)

独立复跑的两个日志与归档逐字节一致。当前工作区的覆盖计数与输入提交结果一致，链接检查报告 0 个失效路径，`git diff --check` 退出 0。移除首轮清单唯一追加的状态标注后，与输入提交原文逐字节一致。 [链接检查输出](../evidence/quality-upgrade-round2-coverage-20261204/link-check.log)

证据范围为 Linux x86_64、Python 3.13.5 的离线主机重放。期限与报警阈值为本试件选择；固定字节和时间均为合成输入，采样时间经试件单独提供，预设有采样时间的样本有效。没有目标板、真实传感器断线、执行器、RS-485 时序或现场数据。真实设备如何传递采样时间与质量、时钟是否可比较、产品适用规范及其条款均待核，未实板。 [执行环境](../evidence/quality-upgrade-round2-coverage-20261204/environment.log)
