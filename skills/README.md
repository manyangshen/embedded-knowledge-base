# 核心 Skill 索引

| 名称 | 触发场景 | 脚本 | 主要产物 |
| --- | --- | --- | --- |
| [读数据手册提取约束](read-datasheet-constraints/SKILL.md) | 需要核算数据手册限值和设计裕量。 | [constraints.py](read-datasheet-constraints/constraints.py) | 约束及裕量清单 |
| [器件与通信方案比较](compare-devices-protocols/SKILL.md) | 需要按约束比较候选方案。 | [score.py](compare-devices-protocols/score.py) | 排序与权重敏感性 |
| [建外设驱动并验证时序](build-peripheral-driver/SKILL.md) | 需要设计外设驱动并核算时序。 | [timing.py](build-peripheral-driver/timing.py) | 时序计算清单 |
| [分析启动失败与崩溃日志](analyze-boot-crash-log/SKILL.md) | 需要分析 Cortex-M 故障寄存器。 | [fault.py](analyze-boot-crash-log/fault.py) | 故障寄存器解码 |
| [排查并发和实时性问题](debug-concurrency/SKILL.md) | 需要核算固定优先级任务响应时间。 | [rta.py](debug-concurrency/rta.py) | 响应时间分析 |
| [分析 RAM、Flash、栈与执行时间](analyze-resources/SKILL.md) | 需要从栈占用文件定位超限函数。 | [stack.py](analyze-resources/stack.py) | 单帧栈排序与告警 |
| [检查协议实现边界](review-protocol-boundaries/SKILL.md) | 需要检查帧边界及异常帧处理。 | [protocol.py](review-protocol-boundaries/protocol.py) | 逐帧检查与观察对照 |
| [制定测试计划生成可执行测试](plan-tests/SKILL.md) | 需要将需求场景转换成测试表。 | [plan.py](plan-tests/plan.py) | 可执行测试表 |
| [整理版本差异与迁移风险](version-diff-migration/SKILL.md) | 需要比较新旧配置并标记迁移风险。 | [diff.py](version-diff-migration/diff.py) | 变更与风险摘要 |
| [审查升级回滚掉电恢复](review-ota-rollback/SKILL.md) | 需要检查各升级状态的掉电恢复路径。 | [ota.py](review-ota-rollback/ota.py) | 恢复路径与缺口清单 |
| [整理现场故障沉淀经验](field-fault-lessons/SKILL.md) | 需要整理故障复盘并统计分类。 | [lessons.py](field-fault-lessons/lessons.py) | 复盘骨架与统计 |
| [带领新手实验检查理解](teach-experiment/SKILL.md) | 需要在实验中检查新手理解。 | [quiz.py](teach-experiment/quiz.py) | 评分与讲解要点 |

## 使用说明

根据触发场景选择 Skill，阅读其“先读什么”、输入模型和适用限制；按样例准备材料，在仓库根目录运行所列命令。对照验收依据审阅输出，保存输入、版本、命令与结果，按异常分支补充证据或修复并复验。每个目录的 example.md 给出任务输入和判据，run-record.md 记录主机样例；主机脚本的成功退出不等于目标硬件或完整工程通过。

每个 Skill 的 `SKILL.md` front matter 只保存 Agent Skills 标准字段；知识库身份、来源、验证状态和关系等保存在同目录的 `kb-manifest.json`。在仓库根目录运行 `python3 tools/validate_skills.py` 检查：参考校验器使用标准库，只接受脚本说明中列出的 YAML 子集，并不替代完整的 Agent Skills 规范校验。
