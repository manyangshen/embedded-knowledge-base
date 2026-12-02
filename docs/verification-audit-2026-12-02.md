# 验证状态审计清单（2026-12-02）

审计范围为 [ID 登记表](id-registry.md)的 189 篇文档与 6 条诊断路径，共 195 个实体。逐项核对原 front matter、对应证据和[知识模型判定标准](knowledge-model.md#验证状态判定)。状态变更 **0** 个；以下 **13** 个实体仅补充 `verification.basis` 的证据路径和局限，状态不变。其他 **182** 个实体的状态和验证字段均未修改，全部保持待复核。

| ID | 原状态 | 新状态 | 证据位置与范围 |
| --- | --- | --- | --- |
| ekb-doc-000180 | 待复核 | 待复核 | `docs/deep/interrupt-and-dma.md` 的验证实验；`eval/results-2026-12-02.md`；主机示例，非目标硬件验证 |
| ekb-doc-000181 | 待复核 | 待复核 | `docs/deep/cache-coherency.md` 的验证实验；`eval/results-2026-12-02.md`；主机示例，非目标硬件验证 |
| ekb-doc-000182 | 待复核 | 待复核 | `docs/deep/rtos-scheduling-priority-inversion.md` 的验证实验；`eval/results-2026-12-02.md`；主机示例，非目标硬件验证 |
| ekb-doc-000183 | 待复核 | 待复核 | `docs/deep/i2c-spi-uart-timing.md` 的验证实验；`eval/results-2026-12-02.md`；主机示例，非目标硬件验证 |
| ekb-doc-000184 | 待复核 | 待复核 | `docs/deep/boot-process-and-linker-script.md` 的验证实验；`eval/results-2026-12-02.md`；主机示例，非目标硬件验证 |
| ekb-doc-000185 | 待复核 | 待复核 | `docs/deep/ota-power-loss-consistency.md` 的验证实验；`eval/results-2026-12-02.md`；主机示例，非目标硬件验证 |
| ekb-doc-000186 | 待复核 | 待复核 | `docs/deep/low-power-design.md` 的验证实验；`eval/results-2026-12-02.md`；主机示例，非目标硬件验证 |
| ekb-doc-000187 | 待复核 | 待复核 | `docs/deep/hardfault-diagnosis.md` 的验证实验；`eval/results-2026-12-02.md`；主机示例，非目标硬件验证 |
| ekb-doc-000188 | 待复核 | 待复核 | `docs/deep/can-bus-deep.md` 的验证实验；`eval/results-2026-12-02.md`；主机示例，非目标硬件验证 |
| ekb-doc-000189 | 待复核 | 待复核 | `docs/deep/linux-driver-model.md` 的验证实验；`eval/results-2026-12-02.md`；主机示例，非目标硬件验证 |
| ekb-fault-000001 | 待复核 | 待复核 | `eval/troubleshoot-skill-eval-2026-12-02.md`；合成输入的串口演示及核对，非实际故障修复回归 |
| ekb-fault-000004 | 待复核 | 待复核 | `eval/troubleshoot-skill-eval-2026-12-02.md`；虚构场景的 HardFault 纸面走查，非实际故障修复回归 |
| ekb-fault-000005 | 待复核 | 待复核 | `eval/troubleshoot-skill-eval-2026-12-02.md`；虚构场景的 I2C 纸面走查，非实际故障修复回归 |

其余记录的适用边界：`projects/*/build-record.md` 是三个独立主机模型的构建测试；`skills/*/run-record.md` 是 Skill 的样例运行，不能代替知识文档或诊断路径的完整验证。[来源检查](source-check-2026-12-02.md)仅检查 URL 可达性，并非内容与版本的独立事实评审。[检索记录](../eval/retrieval-run-2026-12-02.md)和[评测汇总](../eval/results-2026-12-02.md)考察检索或样例，不能证明所返回实体的技术正确性。以上记录没有提供足以升级或判定实体失效的证据。

待复核的主要原因包括目标平台及版本不明、缺少目标硬件和同故障修复回归、成功与必要失败或边界实验未完成，以及缺少可追溯独立评审。主机模型和模拟走查按各自范围保留，不能外推到硬件。
