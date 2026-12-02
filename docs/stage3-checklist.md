# v2 第 3 阶段交付核查表

核查日期：2026-12-02（UTC）。本表按仓库实际文件统计；命令均从仓库根目录执行。退出码 0 表示进程成功，不能替代具体判据或目标硬件实测。

## Skills：12 个

下表逐个重跑各目录运行记录中的样例命令，所有退出码均为 0；完整命令、输入及输出见对应运行记录。

| Skill | 脚本 | 退出码 |
| --- | --- | ---: |
| [读数据手册提取约束](../skills/read-datasheet-constraints/SKILL.md) | [constraints.py](../skills/read-datasheet-constraints/constraints.py)；[运行记录](../skills/read-datasheet-constraints/run-record.md) | 0 |
| [器件与通信方案比较](../skills/compare-devices-protocols/SKILL.md) | [score.py](../skills/compare-devices-protocols/score.py)；[运行记录](../skills/compare-devices-protocols/run-record.md) | 0 |
| [建外设驱动并验证时序](../skills/build-peripheral-driver/SKILL.md) | [timing.py](../skills/build-peripheral-driver/timing.py)；[运行记录](../skills/build-peripheral-driver/run-record.md) | 0 |
| [分析启动失败与崩溃日志](../skills/analyze-boot-crash-log/SKILL.md) | [fault.py](../skills/analyze-boot-crash-log/fault.py)；[运行记录](../skills/analyze-boot-crash-log/run-record.md) | 0 |
| [排查并发和实时性问题](../skills/debug-concurrency/SKILL.md) | [rta.py](../skills/debug-concurrency/rta.py)；[运行记录](../skills/debug-concurrency/run-record.md) | 0 |
| [分析 RAM、Flash、栈与执行时间](../skills/analyze-resources/SKILL.md) | [stack.py](../skills/analyze-resources/stack.py)；[运行记录](../skills/analyze-resources/run-record.md) | 0 |
| [检查协议实现边界](../skills/review-protocol-boundaries/SKILL.md) | [protocol.py](../skills/review-protocol-boundaries/protocol.py)；[运行记录](../skills/review-protocol-boundaries/run-record.md) | 0 |
| [制定测试计划生成可执行测试](../skills/plan-tests/SKILL.md) | [plan.py](../skills/plan-tests/plan.py)；[运行记录](../skills/plan-tests/run-record.md) | 0 |
| [整理版本差异与迁移风险](../skills/version-diff-migration/SKILL.md) | [diff.py](../skills/version-diff-migration/diff.py)；[运行记录](../skills/version-diff-migration/run-record.md) | 0 |
| [审查升级回滚掉电恢复](../skills/review-ota-rollback/SKILL.md) | [ota.py](../skills/review-ota-rollback/ota.py)；[运行记录](../skills/review-ota-rollback/run-record.md) | 0 |
| [整理现场故障沉淀经验](../skills/field-fault-lessons/SKILL.md) | [lessons.py](../skills/field-fault-lessons/lessons.py)；[运行记录](../skills/field-fault-lessons/run-record.md) | 0 |
| [带领新手实验检查理解](../skills/teach-experiment/SKILL.md) | [quiz.py](../skills/teach-experiment/quiz.py)；[运行记录](../skills/teach-experiment/run-record.md) | 0 |

样例中的 SPI 建立时间和数据手册保持时间不合格、协议观察结果有一处不一致、OTA 模型有一条恢复路径缺失；这些是脚本报告出的待处理项，并非脚本运行失败。

## 工作流：6 条

- [新板首次启动](../workflows/new-board-bringup.md)
- [固件发布](../workflows/firmware-release.md)
- [现场偶发故障](../workflows/field-intermittent-fault.md)
- [学习新主题](../workflows/learn-new-topic.md)
- [方案设计评审](../workflows/design-review.md)
- [量产测试与追溯](../workflows/production-test-traceability.md)

## 项目：3 个

以 Linux x86_64 的 GCC 14.2.0 按各 Makefile 的 C11、`-Wall -Wextra -Werror -pedantic -O2` 编译到 `/tmp`，再执行测试；这次重跑和各项目原有记录均为主机环境。

| 项目 | 编译退出码 | 测试退出码 | 验证结果 |
| --- | ---: | ---: | --- |
| [低功耗传感器节点](../projects/resource-constrained-sensor-node/README.md) | 0 | 0 | CRC、环形缓冲、状态及离线缓存测试通过；[记录](../projects/resource-constrained-sensor-node/build-record.md) |
| [电机速度闭环](../projects/realtime-motor-control/README.md) | 0 | 0 | 阶跃模型、限幅及防积分饱和测试通过；[记录](../projects/realtime-motor-control/build-record.md) |
| [联网网关设备](../projects/connected-gateway-device/README.md) | 0 | 0 | MQTT 子集边界及模拟 OTA 回滚测试通过；[记录](../projects/connected-gateway-device/build-record.md) |

重跑编译命令模板：`gcc -std=c11 -Wall -Wextra -Werror -pedantic -O2 -Iprojects/<项目目录>/src projects/<项目目录>/src/<源文件> projects/<项目目录>/tests/main.c -o /tmp/ekb-stage3-<项目目录> -lm`，然后运行生成的程序。源文件依次为 `node.c`、`control.c`、`gateway.c`。这些结果不代表目标编译、真实联网、硬件掉电或实机控制验证。

## 助理 CLI 回归

| 命令 | 退出码 | 结果 |
| --- | ---: | --- |
| `python3 assistant/assistant.py search '串口偶尔丢字节' --top 3` | 0 | 返回 3 条，首条为串口丢字节诊断路径。 |
| `python3 assistant/assistant.py demo-troubleshoot` | 0 | 输出四轮模拟排障和回归建议。 |
| `python3 assistant/assistant.py tool stack-analysis --input assistant/examples/03-tool-stack/input.su --out /tmp/ekb-stage3-stack-report.txt` | 0 | 输出单函数栈占用报告，默认阈值 100 字节。 |

## 链接与工作区

- `python3 tools/check_links.py`：失效链接 **0**，退出码 **0**；仅检查本地 Markdown 链接目标，不检查外链、锚点及内容正确性。
- `git status --short --untracked-files=all`：修改 **4** 个、未跟踪新增 **102** 个，共 **106** 个文件；按文件而非折叠目录计数，包含本核查表。
- 未提交、未推送；工作区包含整合前已有的阶段 3 文件和 `docs/id-registry.md` 修改。

[覆盖矩阵](coverage-matrix.md)记录 14 域评级与证据边界。
