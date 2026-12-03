# 第三轮 pending 条目验证升级

| 记录项 | 值 |
| --- | --- |
| 请求模型 | `gpt-6.2-sol` |
| 推理档 | `high`（跨文件） |
| 输入提交 | `21db237`（`21db2379951b3676758498284d4c6775114dab83`） |
| 产物路径 | `docs/quality-upgrade-round3-pending5-2026-12-04.md`、`evidence/pending5-r3-20261204/` |
| 日期 | 2026-12-04（任务记录日期，主机于 2026-12-03 UTC 实际执行） |

首次运行 `python3 eval/count_verification_levels.py` 得到 91 条 `pending`。该命令输出分层计数，逐项清单来自 ID 登记表和文档头部，并与输入提交核对。选取已经有具体操作或输入与判据的案例，在 Linux x86_64 主机上补齐可执行脚本。五条均已实跑，脚本退出码均为 0。 [基线计数](../evidence/pending5-r3-20261204/count-before.txt) · [91 条清单](../evidence/pending5-r3-20261204/pending-before.tsv) · [执行环境](../evidence/pending5-r3-20261204/environment.txt) · [复现命令](../evidence/pending5-r3-20261204/README.md)

## 选择依据、结果与范围

| 条目 | 选择依据 | 提升后层级 | 主机实跑结果与范围 |
| --- | --- | --- | --- |
| `ekb-doc-000072` [I2C无应答](../05-问题速查/I2C无应答.md#实战示例) | 原案例给出 START 后第九拍 SDA 的判据，可用合成数字采样重放。 | `simulated` | 地址字节 `0xA0` 解码为 `0x50` 写操作。第九拍为高时报 NACK，为低时报 ACK，采样截断时报不完整。实际总线和故障根因待目标验证。 [原始输出](../evidence/pending5-r3-20261204/ekb-doc-000072.txt) |
| `ekb-doc-000104` [GCC与Makefile](../08-工具链与调试/GCC与Makefile.md#实战示例) | 原案例指定两个 C 翻译单元、`make -n` 和漏链 `foo.o` 的对照，主机 GCC 和 Make 可直接运行。 | `host-compiled` | `make -n` 输出构建命令且未生成文件。GCC 分别编译并链接，程序打印 `foo() = 42` 后退出 0。漏链 `foo.o` 时 GCC 退出 1 并报告 `foo` 未定义。范围限 Linux x86_64 主机构建。 [原始输出](../evidence/pending5-r3-20261204/ekb-doc-000104.txt) |
| `ekb-doc-000106` [Git规范](../08-工具链与调试/Git规范.md#实战示例) | 原案例给出 `git show --stat`。可选两个既有提交分别代表固件源文件和板级配置，直接执行只读走查。 | `simulated` | 用完整 ID 走查 `cb5053b` 和 `f6a3c6e`，并用 `git diff-tree` 交叉核对两条指定路径分别出现在哪个提交中。范围限文件变更追溯示例。 [原始输出](../evidence/pending5-r3-20261204/ekb-doc-000106.txt) |
| `ekb-doc-000113` [串口工具](../08-工具链与调试/串口工具.md#实战示例) | 原案例给出固定字节 `41 0D 0A`，可用 Linux 伪终端对比原始接收和换行显示。 | `simulated` | 原始模式收到 `41 0D 0A`，文本视图将 CRLF 显示为一个换行。启用 `ICRNL` 后收到 `41 0A 0A`。实际 UART 参数、电平和链路待目标验证。 [原始输出](../evidence/pending5-r3-20261204/ekb-doc-000113.txt) |
| `ekb-doc-000116` [逻辑分析仪](../08-工具链与调试/逻辑分析仪.md#实战示例) | 原案例给出 10 µs、18 µs 两个上升沿和预期频率，可由两段理想脉冲模拟采样。 | `simulated` | 1 µs 采样得到 8 µs 周期和 125 kHz。使用相同采样起点并改为 4 µs 间隔时，两个脉冲均漏采。仪器门限和实际信号待验证。 [原始输出](../evidence/pending5-r3-20261204/ekb-doc-000116.txt) |

按[知识模型的层级定义](knowledge-model.md#验证证据层级判定)更新条目元数据和覆盖矩阵。五条的验证状态均保留“待复核”。本轮未做实板验证。 [覆盖矩阵](coverage-matrix.md#附录123-篇逐项映射) · [逐项层级核对](../evidence/pending5-r3-20261204/level-delta.txt)

## 复跑

| 层级 | 输入 | 复跑 | 变化 |
| --- | ---: | ---: | ---: |
| `host-compiled` | 47 | 48 | +1 |
| `simulated` | 14 | 18 | +4 |
| `source-listed` | 54 | 54 | 0 |
| `pending` | 91 | 86 | −5 |
| 合计 | 206 | 206 | 0 |

计数复跑退出 0。eval 单元测试 7 项通过，公开路线正确命中 36 题，3 项 CLI 断言全部通过。链接检查前后均报告相同的 7 个已有失效路径，均指向另一工作区的 PCB 记录。 [复跑计数](../evidence/pending5-r3-20261204/count-after.txt) · [单元测试](../evidence/pending5-r3-20261204/eval-unittest.txt) · [路线验收](../evidence/pending5-r3-20261204/eval-route.txt) · [链接检查](../evidence/pending5-r3-20261204/links-after.txt)
