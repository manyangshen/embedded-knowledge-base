# 第四阶段：排障与 Skill 评测记录（2026-12-02）

## 范围与环境

- 评测者：执行者人工走查与判定；工作目录为仓库根目录。基线 Git HEAD：`00e7944191b87858235abe1679e5d872ba9eca50`；工作区本来已有未提交修改，包含 `assistant/assistant.py`，因此演示结果对应当时的工作区，而不单是 HEAD。本次未改该文件。评测后的工作区还包含下述修复与本报告。
- Linux 6.18.54-instabox，x86_64，Python 3.13.5，运行时间 2026-12-02 UTC。脚本均为本机执行；输入及两条走查中的证据为合成数据，没有目标板或真实故障实测。退出码 0 仅说明样例处理完成，脚本报告设计缺陷不等于样例失败，也不代表目标设计合格。
- 本记录按本次指定任务逐项核对，不是 [评测框架](README.md) 的公开集/保留集盲测，不报告检索命中率或硬件验证通过率；无需修改样例验收依据。

## 串口丢字节四轮核对

命令 `python3 assistant/assistant.py demo-troubleshoot`，退出码 **0**。以下引用和比较针对[串口诊断路径](../docs/diagnosis/serial-byte-loss.md)。输入和检查结果均为演示内模拟数据。

| 轮次 | 实际行为与依据 | 核对结论和不一致项 |
| --- | --- | --- |
| 1 缺信息 | 索取两端型号与配置、波特率、突发负载、UART 错误标志、各层序号和中断/DMA 配置。模拟反馈 115200、8N1、长突发高负载时缺字节且 ORE 上升；芯片、FIFO、驱动版本待补。 | 与缺信息清单方向一致但**不完整**：没有明确逐项索取接线共地、收发器/手册版本、时钟源和实测频率、采样、RS485 DE/RE、RTS/CTS、复现概率、最近改动、DMA 标志、缓冲高水位、固件/编译器及应用代码。可将“配置”等视为概括，但不能认为逐项问齐；后续需按清单补齐。 |
| 2 选检查 | 针对突发时 ORE 上升，比较最长中断服务延迟、FIFO 剩余容量、字节到达周期，同时记录分层计数；随后模拟 87 µs/字节、2 字节余量、最长延迟 300 µs，ORE 在缺口附近增加。 | 与“突发时 ORE/溢出”行的检查及判据一致；约 300/87≈3.45 个字节周期，超过两字节余量，支持溢出假设。精确占用仍取决于到达相位和硬件行为；这不是硬件实测。无实质矛盾。 |
| 3 缩小范围 | 认为模拟结果支持服务延迟相关接收溢出，但根因未确认；要求单因素调整、保留前后证据并检查其他层。随后模拟只缩短关中断时间，同量数据 ORE 与缺口消失，尚未达到最长时间和最大负载。 | 符合决策表对缩短延迟的对照判据与实验“每次改变一个因素”的要求；对照增强因果证据，但演示没有采齐芯片及其他层信息，也未覆盖验收范围，不能宣布根因或修复已充分验证。无实质矛盾。 |
| 4 验证办法 | 要求按预设数据量/时长回归原始突发、最大负载和其他边界，记录发送及接收各层序号、错误/溢出数与时长，核对电气时序；达到预设判据才在实测范围判通过。 | 符合验证与实验的核心要求。表述比原文简略：未明确列出不同帧长、启停恢复、并发中断、流控切换、温度和供电条件，也未单列校验及各层计数一致；“其他边界”不能替代逐项测试。文档要求各层一致、错误/溢出为零且满足预设覆盖，应按原文补测；没有与文档相反的指令。 |

## 纸面走查一：偶发 HardFault

依据：[HardFault 诊断路径](../docs/diagnosis/hardfault-intermittent.md)。**虚构场景**：某 Cortex-M4 板在大包 DMA 接收和高中断负载时偶发 HardFault，低负载不复现；有与运行版本匹配的 ELF/map、任务/中断栈与 DMA 跟踪。未指定具体芯片或虚构器件限值，必须先取得目标手册再执行。以下分步证据是假设后续采集到的结果，不是现场事实。

| 步骤 | 判断依据与所选分支 | 预期下一步及指引是否明确 |
| --- | --- | --- |
| 缺信息 | 已知负载、映像、ELF/map 和部分跟踪；仍须补芯片/板卡、手册勘误、构建选项、异常堆叠帧与有效性、EXC_RETURN、MSP/PSP、故障寄存器/地址有效位、栈范围与高水位/嵌套、DMA 地址宽度计数及所有权、指针生命周期、时钟供电/Flash 和最近改动。 | 清单逐项给出用途；先固定版本与验收次数，按实验第 1–2 步保存现场、核对内核和现场有效性，明确。 |
| 有效现场 | 假定采得有效帧和状态并经匹配 ELF 反汇编，发生故障的指令位于访问已被改写数据的代码；实际内存/寄存器表明不支持将该 PC 单独认定为首次破坏。 | 可执行实验第 2 步要求核对有效位和先前事件；不靠 PC 断言根因，继续看保护记录，明确。 |
| 栈分支 | 假定故障时 MSP/PSP 均在各自有效范围，保护区未命中，记录到的负载下高水位有余量；但尚未覆盖最坏调用及嵌套。 | “栈指针越界、栈帧或哨兵损坏”暂不命中；不能按排除条件彻底排除栈，继续扩大最坏栈与嵌套记录。表格和实验均明确。 |
| DMA 分支 | 假定捕获接收缓冲相邻哨兵改变，DMA 当次计数按传输宽度换算后超过缓冲容量，时间早于 HardFault；仅有计数异常还不证明实际写者。选择“缓冲相邻内存改变、DMA 错误或计数异常”。 | 核对宽度、计数、边界、地址增量和 DMA 可访问区及所有权；用监视点或哨兵和事件时序定位首次破坏。决策表给出明确操作与捕获 DMA 越界的判据；不能仅凭关联认根因。 |
| 对照与验证 | 假定监视/总线跟踪证明 DMA 写越界；只纠正长度换算后相同输入和负载下哨兵不再改变、故障未重现。 | 该对照支持根因；依文档覆盖最大 DMA 长度、栈深、中断嵌套、时钟/电压边界、不同构建及约定次数和时长，记录故障数和现场，未达覆盖不判通过。指引明确；无需修补路径。 |

## 纸面走查二：I2C 偶发 NACK 与总线挂死

依据：[I2C 诊断路径](../docs/diagnosis/i2c-nack-bus-hang.md)。**虚构场景**：单主机与多个从机的 I2C 总线在写事务被中断后偶发超时，空闲时 SDA 低、SCL 高；地址阶段先前也偶发 NACK。主机日志与波形有时间戳，允许的业务中断条件尚待确认。下列逐步新增证据均为假设，不代表实测。

| 步骤 | 判断依据与所选分支 | 预期下一步及指引是否明确 |
| --- | --- | --- |
| 缺信息 | 已知单主、多从、写中断后 SDA 低/SCL 高和日志；仍需器件型号及手册、地址脚、供电时序、原理图/上拉/并联电阻与电压、线长电容、速率与地址表示、事务、拉伸超时、原始波形和复现率，确认其他主机与恢复对业务影响。 | 清单覆盖这些项目；先固定验收次数和允许中断条件并测各端电源与波形，明确。 |
| 地址 NACK | 假定失败帧的地址、方向、事务顺序与时序经手册和原始波形核对均正确，电源就绪、当时不处于手册给出的忙或拉伸窗口。选择“地址阶段或特定事务 NACK”及“写入后短时 NACK”检查。 | 在这些有证据的失败事务范围内可排除对应地址/忙假设，不能外推其他事务。若关键波形不完整则保持未知。表中排除条件明确；继续查电气与挂低。 |
| 电气分支 | 假定主机和最远从机在故障覆盖条件下实测上升沿、电平、灌电流及供电都满足具体器件限值，错误仍出现。 | 上拉及供电两个分支在所测范围内缺少支持，不可排除未覆盖的最大负载；保留波形。查空闲 SDA 低的拉低源，明确。 |
| 挂死分支 | 假定安全隔离后确定某从机持续拉低 SDA，SCL 可释放为高；系统和该器件手册允许总线清除，且确认无其他主机正在使用。选择“空闲时 SDA 低，或 SCL 持续低”。 | 先停止事务、检查短路；释放 SDA，以开漏方式最多产生 9 个 SCL 脉冲，每次确认 SCL 实际升高并检查 SDA，释放后按协议生成 STOP，恢复控制器并确认空闲；不能主动驱动高。若 SCL 低、短路或 SDA 仍未释放则停止并按手册复位/隔离，必要时断电，记录未完成事务。实验第 3 步明确；如许可未知应先取得许可，不能直接脉冲。 |
| 对照与验证 | 假定发现该从机被截断事务后停留在未结束状态，经允许的恢复后释放 SDA；只修复主机中断事务后的有界清理，再相同次数对照无挂死。 | 此现象支持该原因但仍需检查设计及其他设备；按文档覆盖最大线长/电容/速率、供电温度、忙和拉伸、SDA/SCL 卡低、恢复失败、正常重试及预设长稳次数和时长。故障注入要在约定时间内报告并恢复或进入定义的失败状态；覆盖不足不判通过。指引明确，无需修补路径。 |

## 12 个 Skill 样例

各行命令为仓库根目录完整命令，输入来自各目录 `example.md` 指定的同目录样例；命令与输出按原验收依据人工核对。首次运行 6/12 成功；另 6 个因 `SKILL.md` 命令指向错误路径失败，修正命令后复验。下表为**最终结果 12/12 成功**；“不合格”“不一致”“不完备”若为样例要求识别的设计问题，正确识别即评测成功。

| Skill | 实际命令（修正后） | 退出码 | 关键输出与判定理由 | 最终判定 |
| --- | --- | --- | --- | --- |
| 读数据手册提取约束 | `python3 skills/read-datasheet-constraints/constraints.py skills/read-datasheet-constraints/input.csv` | 0 | 建立时间 +20 ns 合格、供电 +0.3 V 合格、保持 −10 ns 不合格，来源表 7/4/7 均保留。 | 成功 |
| 器件与通信方案比较 | `python3 skills/compare-devices-protocols/score.py skills/compare-devices-protocols/input.json` | 0 | 乙、甲均 0.7500 且乙在前；提高成本甲居首，提高速度或可靠性乙居首。 | 成功 |
| 建外设驱动并验证时序 | `python3 skills/build-peripheral-driver/timing.py skills/build-peripheral-driver/input.json` | 0 | I2C 100000 Hz、建立/保持合格；SPI 2000000 Hz、建立不合格；UART 分频 69、误差 +0.644% 合格。 | 成功 |
| 分析启动失败与崩溃日志 | `python3 skills/analyze-boot-crash-log/fault.py --cfsr 0x00008200 --hfsr 0x40000000 --bfar 0x20001000 --mmfar 0x00000000` | 0 | 输出 PRECISERR、BFARVALID、FORCED；BFAR `0x20001000` 有效，MMFAR 有效位未置位，并提示检查故障指令。 | 成功 |
| 排查并发和实时性问题 | `python3 skills/debug-concurrency/rta.py skills/debug-concurrency/input.json` | 0 | 采样阻塞 0.5、响应 1.5/截止 5；处理阻塞 1、响应 4/截止 10，均可调度。 | 成功 |
| 分析 RAM、Flash、栈与执行时间 | `python3 skills/analyze-resources/stack.py --limit 100 skills/analyze-resources/input.su` | 0 | parse 144 B 居首超限；worker 64 B、irq 32 B 未超限；提示动态栈界限与调用链。 | 成功 |
| 检查协议实现边界 | `python3 skills/review-protocol-boundaries/protocol.py skills/review-protocol-boundaries/input.json` | 0 | 值上下界有效；值/地址越界、CRC 损坏、截断均识别；错误处理示例预期拒绝、观察接受、不一致。错误提示修复后再次复验，仍满足判据。 | 成功（首次命令失败，修复后成功） |
| 制定测试计划生成可执行测试 | `python3 skills/plan-tests/plan.py skills/plan-tests/input.json` | 0 | REQ-01-T01/T02 均含前置条件、步骤、预期和 1 秒内的定量判据。 | 成功（首次命令失败，修复后成功） |
| 整理版本差异与迁移风险 | `python3 skills/version-diff-migration/diff.py skills/version-diff-migration/old.conf skills/version-diff-migration/new.conf` | 0 | BAUD 9600→115200、FEATURE 新增、LEGACY 删除，共 3 项且带风险；BUFFER_SIZE 未列为变更。 | 成功（首次命令失败，修复后成功） |
| 审查升级回滚掉电恢复 | `python3 skills/review-ota-rollback/ota.py skills/review-ota-rollback/input.json` | 0 | 检查 6 个状态；下载中→旧版，待确认→回滚中→旧版，写入中断缺路径；不完备 1 个。 | 成功（首次命令失败，修复后成功） |
| 整理现场故障沉淀经验 | `python3 skills/field-fault-lessons/lessons.py skills/field-fault-lessons/input.json` | 0 | 输出 F01–F03 复盘骨架；通信 2、供电 1，接线 2、未知 1，总计 3。 | 成功（首次命令失败，修复后成功） |
| 带领新手实验检查理解 | `python3 skills/teach-experiment/quiz.py skills/teach-experiment/questions.json skills/teach-experiment/answers.json` | 0 | Q1 正确、Q2 错误，均有讲解，得分 1/2。 | 成功（首次命令失败，修复后成功） |

首次失败详情：六条原命令分别为 `python3 skills/protocol.py skills/review-protocol-boundaries/input.json`、`python3 skills/plan.py skills/plan-tests/input.json`、`python3 skills/diff.py skills/version-diff-migration/old.conf skills/version-diff-migration/new.conf`、`python3 skills/ota.py skills/review-ota-rollback/input.json`、`python3 skills/lessons.py skills/field-fault-lessons/input.json`、`python3 skills/quiz.py skills/teach-experiment/questions.json skills/teach-experiment/answers.json`。六次退出码均为 2，Python 输出 `can't open file ... [Errno 2] No such file or directory`；根因是脚本实际位于各自 Skill 子目录。各条修正命令、退出码及复验结果见上表。

## 异常输入

临时文件目录 `/tmp/ekb-skill-eval-2026-12-02/`；以下内容足以重建输入。均未出现 traceback。

| 类别与输入 | 命令 | 退出码与关键输出 | 判定 |
| --- | --- | --- | --- |
| 缺失信息：CSV 内容 `parameter,unit,direction,limit,actual` 换行 `建立时间,ns,min,100,120`，缺 `source` 列。 | `python3 skills/read-datasheet-constraints/constraints.py /tmp/ekb-skill-eval-2026-12-02/missing.csv` | 2；`输入错误: 缺少字段: source` | 通过：指出缺失列，未生成误导结果。 |
| 错误输入：`{"frames":[{"name":"坏帧","hex":"GG","observed":"拒绝"}]}`。 | `python3 skills/review-protocol-boundaries/protocol.py /tmp/ekb-skill-eval-2026-12-02/invalid-hex.json` | 初次 2；`输入错误：non-hexadecimal number found in fromhex() arg at position 0`。改进后复验 2；`输入错误：帧 坏帧 的 hex 不是有效的十六进制字节串`。 | 通过：原先已拒绝且无崩溃，但底层英文提示缺帧名；改进后中文指出帧和字段。 |
| 错误输入：`{"tasks":[{"name":"采样","priority":1,"period":-5,"execution":1,"deadline":5,"blocking":0}]}`。 | `python3 skills/debug-concurrency/rta.py /tmp/ekb-skill-eval-2026-12-02/negative-period.json` | 2；`输入错误: period 必须为有限正数，blocking 可为零` | 通过：说明数值约束，未输出可调度结论。 |

## 修复清单与复验

1. 六个 Skill 的 `SKILL.md` 中运行命令将 `skills/脚本.py` 更正为各自的 `skills/目录/脚本.py`，不改验收依据或输入。六个原失败项重新按文档命令执行，均退出 0、满足原有样例判据，详见上表。
2. [协议边界脚本](../skills/review-protocol-boundaries/protocol.py) 捕获非法十六进制解析异常并报告帧名、字段及中文原因；非法样例复验退出 2 且提示清楚，原正常样例复验退出 0 且七项输出仍满足验收。
3. 两条诊断路径的所选场景均能从缺信息、决策表走到验证，未发现需要修改的分支缺口。串口演示的信息与验证项表述简略，具体遗漏见四轮表；本次保留这一评测发现，未修改演示。

## 链接检查

在仓库根目录运行 `python3 tools/check_links.py`，退出码 0，输出 `失效链接: 0`。

## 后续修复与复验（2026-12-02）

上述四轮表及修复清单第 3 项是修复前的历史记录。本次修改 [助理演示](../assistant/assistant.py)，第 1 轮逐项补充接线共地、器件和手册、时钟与采样、方向与流控、复现条件、DMA 标志、高水位及软件版本和应用代码；第 4 轮明确不同帧长、启停恢复、最大突发、并发中断、流控切换、温度/供电/负载，以及序号、校验、各层计数一致、错误和溢出为零、手册限值和预设覆盖。保留单因素对照和仅在所测范围判通过的边界。

在仓库根目录执行 `python3 assistant/assistant.py demo-troubleshoot`，退出码 **0**。逐项对照[串口诊断路径](../docs/diagnosis/serial-byte-loss.md)的“缺什么信息”“可执行实验”和“修复后验证”：此前记录的首轮与末轮遗漏已在输出中出现，第 2、3 轮仍保留原检查及模拟对照。修复后四轮表述核对 4/4；输入仍为模拟，演示没有采集目标板数据，也没有实际完成所列验证。
