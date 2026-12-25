---
id: ekb-doc-000200
title: NET-01 离线缓存后链路恢复不补发
entity_type: doc
content_form: 案例
aliases: ["NET-01", "离线缓存后链路恢复不补发", "断网恢复后缓存数据不上传", "没有新采样时离线数据无法补发"]
keywords: ["离线缓存", "链路恢复", "不补发", "补传", "采样事件", "状态机", "FIFO", "接收端", "重复判别"]
domain: ["嵌入式开发"]
lifecycle: ["调试", "验证"]
user_tasks: ["排查离线缓存恢复后不补发", "验证接收端重复判别"]
depth: 实践
platforms: ["单线程 C 主机状态机及 Python 接收端"]
versions: [{"component": "业务项目", "scope": "acc501d、866810a、421a925；知识库基线 71ede80"}]
sources: [{"location": "examples/net01/evidence/stage3-tests.txt", "note": "主机 C 与 Python 接收端原始记录"}, {"location": "examples/net01/evidence/net01-before.txt", "note": "修复前主机记录"}, {"location": "examples/net01/evidence/net01-after.txt", "note": "修复后主机记录"}]
verification_level: host-tested
verification: {"status": "主机测试及接收端验证，未实板", "basis": "主机状态机和 Python 接收器；未验证无线链路与目标板"}
updated: "2026-12-24"
relations: []
---
# NET-01 离线缓存后链路恢复不补发

## 零基础原理与最小实验

把队列想成一排信件：离线采样将信件依次放进去，链路恢复只是邮路可用，并不会自动让程序取信。程序还需要在恢复时被调用，并在没有新采样时主动检查和发送队首。先进先出（FIFO）是先存先取；每次只取一封，多次发送机会才能排空。可先读[缓冲与队列](../routes/time-and-dataflow.md#缓冲与队列)。

要重现断网恢复后不补发，按[运行命令与证据](#运行命令与证据)做一次对照实验。离线存入 101、202、303、404，恢复后不触发新采样，提供五次发送机会。预测每次队列数量，再比较修复前 0/4 与修复后 4/4；第五次不应有帧。这里发送指状态机输出帧给调用者，不等于无线送达。

## 适用条件与根因

适用于单线程调用的采样状态机、RAM FIFO 中已有待发数据，且链路恢复后调用者继续调度、提供发送机会的情形。先记录定时事件、状态、队列数、丢弃数、链路就绪和输出容量；如果数据未入队、队列溢出、发送后丢包或无线连接本身未恢复，要沿各自路径调查，不能直接套用此根因。

旧实现只在采样事件推进到 `NODE_REPORT` 时发送；离线采样完成后停在 `NODE_SLEEP`，单独的链路就绪事件不触发报告。修复后在 `NODE_SLEEP` 无采样定时事件时，链路就绪且输出缓冲足够就发送一个队首；每次调用至多一帧。短缓冲保留队首供重试。

**同时事件策略**：在 `SLEEP` 同时出现采样定时和链路就绪时采样优先，先进入 `SAMPLE`，下次调用入队，再在 `REPORT` 发送最老队首。队列满时先拒绝新样本并增加丢弃计数，即使之后可以发送；`SAMPLE` 与 `REPORT` 不保存定时事件，调用者须在 `SLEEP` 提供，链路就绪和缓冲空间须在需要的调用中重新提供。

## 运行命令与证据

在知识库根目录，需 GCC、Python 3；使用本库随附的[复现实验材料](../../examples/net01/)。两版使用同一个独立验收，前者故意失败、退出 1，后者应退出 0：

```sh
gcc -std=c11 -Wall -Wextra -Werror -pedantic -O2 -Iexamples/net01/before examples/net01/before/node.c examples/net01/tests/net01_acceptance.c -o /tmp/net01-before
/tmp/net01-before
gcc -std=c11 -Wall -Wextra -Werror -pedantic -O2 -Iexamples/net01/after examples/net01/after/node.c examples/net01/tests/net01_acceptance.c -o /tmp/net01-after
/tmp/net01-after
gcc -std=c11 -Wall -Wextra -Werror -pedantic -O2 -Iexamples/net01/after examples/net01/after/node.c examples/net01/tests/e2e_source.c -o /tmp/offline_e2e_source
python3 examples/net01/tests/test_receiver.py
```

两组不同样本的四次恢复机会，旧版各 **0/4**，队列各剩 4、丢弃 0；修复后各 **4/4** 合法且按序，队列 0、丢弃 0，第五次无帧。查看[修复前原始输出](../../examples/net01/evidence/net01-before.txt)、[修复后原始输出](../../examples/net01/evidence/net01-after.txt)和[接收端原始记录](../../examples/net01/evidence/stage3-tests.txt)，含命令、环境、帧字节、CRC 损坏和重复注入结果；[验收源码](../../examples/net01/tests/net01_acceptance.c)含同时事件和短缓冲检查，[接收端测试](../../examples/net01/tests/test_receiver.py)对 C 生成帧做解码。

## 接收端重复判别与证据边界

帧是 `A5 02 VH VL CH CL`：`VH VL` 是 **16 位样本值**，最后两字节是 CRC；原协议**没有 16 位序号，也没有时间戳**。接收端在同一进程内以完整有效帧的字节为依据，将再次出现的相同帧标为 `possible_duplicate`，仍保留记录；相同样本值生成相同帧，无法区分传输重复与两次真实的相同采样，进程重启后历史清空。测试注入重复帧时接收 5 条、标记 1 条可能重复并保留，不证明可靠去重。

若扩展协议使用 **16 位序号**作为每次采样的身份依据，重传应沿用同一序号，并结合设备及会话/启动标识、回绕与重启规则和去重窗口；单独 16 位序号会回绕，不能无限期唯一。当前实现没有这些字段，以上是设计建议，不能据此声称本案例已按序号去重。

证据等级：**主机测试 + 接收端，未实板**。上述是主机 C 状态机向 Python 接收器交帧，未验证目标硬件、无线送达、ACK、复位持久化或时序功耗。RAM 队列复位丢失；实际系统仍需目标板和链路证据。
