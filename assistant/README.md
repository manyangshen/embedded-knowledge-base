# 嵌入式知识库最小助理

本入口以 Python 3 标准库扫描仓库 Markdown，提供带定位的关键词检索、串口排障模拟和 GCC 单函数栈占用工具入口。不安装第三方依赖；在仓库根目录执行以下命令。检索到的文档仍须根据其平台、版本、验证状态和证据判断适用性。

## 索引与评分

每次执行 `search` 时扫描 Markdown 文件，读取顶部 front matter 中的 `id`、`title`、`aliases`、`keywords`、`platforms`、可选的 `requires` 和 `verification.status`，并按 Markdown 标题切分正文小节（跳过代码块中的标题）。未迁移的文档使用标题或文件名，缺失 ID、平台和状态时明确显示未知。解析器支持仓库现用的标量、行内及分行字符串数组和行内或分行的验证状态，不是通用 YAML 解析器。`.git`、`.venv`、`node_modules`、`__pycache__` 目录不扫描。检索会跳过 `eval/`、生成目录 `site/` 和维护批次日志。

英文和数字按词边界匹配，中文按连续子串及二元组匹配；加入 UART/串口、DMA、HardFault、NACK、cache 及丢字节等内置别名，并匹配各文档的元数据别名。标题和别名的命中权重高于关键词及正文；中文二元组只提供有限加分，单独一个二元组不足以构成命中。对声明 `requires` 的案例，如果问题明确否定其中必要条件，则不返回该案例；未提及条件不会视为否定。此规则只识别紧邻术语的常见否定表达，不构成完整语义理解。排序也考虑首选小节里原问出现的英文标识符和连续三个汉字的匹配，同分按路径排序。每个结果给出匹配原因、平台、按路径归类的内容类型、验证状态、ID、小节、路径和下一步。缺少 ID 时不会编造；零结果退出码为 0，并提示更换关键词及查看[覆盖矩阵](../docs/coverage-matrix.md)。

## 用法

```sh
python3 assistant/assistant.py search '串口偶尔丢字节' --top 5
python3 assistant/assistant.py demo-troubleshoot
python3 assistant/assistant.py tool stack-analysis --input assistant/examples/03-tool-stack/input.su --out /tmp/stack-report.txt
```

演示从 [模拟输入](examples/02-troubleshoot-serial/input.txt) 读取用户各轮反馈，所有结论均为模拟而非实际硬件测量。栈分析调用 [现有脚本](../skills/analyze-resources/stack.py)，可用 `--limit` 指定单函数告警阈值（单位字节，默认 100）。输出文件的父目录需已存在；脚本失败时返回非零且不写入报告。单帧排序不等于调用链总栈，仍需核实动态栈、递归、中断和目标环境。退出码 0 仅表示脚本处理成功。

## 限制与回归

这是关键词检索，非语义理解，也不能从词语共现推断根因；短词、别名歧义和口语表达可能导致误报或漏报。小节定位依据文本匹配，不保证是问题的最佳答案；按路径分类也只是导航，不是质量或验证等级。前端不自动读取手册、联网或执行目标硬件实验。无匹配不代表知识库一定缺失。元数据解析只覆盖上述常见格式，不支持复杂 YAML，索引每次重建，规模增大时会变慢。

回归样例：

- [精确来源问答与三种检索](examples/01-exact-qa/run-record.md)。
- [串口排障模拟](examples/02-troubleshoot-serial/run-record.md)。
- [栈分析工具](examples/03-tool-stack/run-record.md)。

按各记录中的命令从仓库根目录重新运行，对照真实输出与退出码；文档、元数据或索引变化会使排序和文本发生变化，应人工复核引用。最后执行 `python3 tools/check_links.py`。这些样例是功能回归，并非 [eval 评测框架](../eval/README.md) 中的完整独立评测，也不能据此宣称通过其门槛。

## 分析日志、配置或表格

`analyze` 接受 UTF-8 文件或标准输入，默认按文本处理；CSV 必须显式指定 `--format csv`，包括表头。命令在仓库根目录运行：

```sh
printf '%s\n' 'Rx buffer should be placed in a nocache memory region' | python3 assistant/assistant.py analyze
printf '%s\n' 'CONFIG_DCACHE=y' | python3 assistant/assistant.py analyze
python3 assistant/assistant.py analyze --format csv --input tools/data/repair-simpson.csv
```

输出包含引用文档和小节、适用条件、当前判断、缺失证据及成本最低的下一次验证。报错原文和相关配置项使用有限规则匹配；未知文本给出通用补证建议。CSV 若有 `firmware,hardware,observed,returns,window_start,window_end` 表头，则按[返修分组工具](../docs/decisions/repair-analysis.md#示例记录合成数据)验证并描述各组及总体比例。固件和硬件交叉分组完整时，还可[按统一硬件构成比较](../docs/decisions/repair-analysis.md#固定硬件构成后再比返修率)。另支持表头恰为 `start_us,end_us,current_ua` 的[电流测量区间](../docs/problems/battery-standby-current.md#唤醒脉冲和平均电流)，按时长加权积分。其他结构只报告行列数并要求字段解释。输入格式错误或空输入退出 2，成功处理退出 0 不代表诊断正确或测试通过。规则不理解所有否定、格式及上下文；配置片段不能代替最终构建结果，比例不能证明因果关系。请去除密钥及敏感信息并人工核对引用。

## 通信取证练习

先手工判断，再把同一份合成记录交给助理。两种格式都支持标准输入和 `--input 文件名`，在仓库根目录运行。

```sh
printf '%s\n' '{"ore":0,"queue_full":1,"sequence_gaps":1}' | python3 assistant/assistant.py analyze --format uart
printf '%s\n' 'S A0 A 10 A Sr A1 A 12 A 34 N P' | python3 assistant/assistant.py analyze --format i2c
```

| 输入 | 看哪条证据 | 改一个条件再试 |
| --- | --- | --- |
| [UART 单窗口计数 JSON](../docs/problems/uart-layer-loss.md#uart-的-ore-和队列满怎么区分) | 队列满增加一次。只凭计数无法确认拒绝了哪一帧。完整字段与单位见[脚本说明](../docs/problems/uart-layer-loss.md#可运行诊断脚本)。 | 删除 `ore` 字段，观察未知项。用 `"ore":1` 代替原值，检查能否同时看到两层线索。 |
| [I2C 单笔解码记录](../docs/problems/i2c-speedup-read-errors.md#i2c-最后一个字节的-nack-是谁发的) | `A0` 和 `A1` 都指向七位地址 `0x50`。第 45 拍由主机结束读取，另查预期长度。 | 把 `Sr` 后面换成 `A1 N P`，检查第 27 拍是否变成读地址无应答。 |

UART 字段需唯一且是非负整数增量。I2C 只接受普通七位地址和明确的应答位。格式不支持或输入不完整会退出 2。两种格式都不会自动识别原始仪器文件，也不会判定整机合格。

## Linux 启动日志

若内核在等根设备，先用 `python3 assistant/assistant.py analyze --format linux --input tools/data/qemu-root-boot.txt` 查看[六组启动摘录](../tools/data/qemu-root-boot.txt)。前两组 Debian 客体都有相同的等待消息，只有一组[枚举到实验所接的 PCI 块设备](../docs/routes/buildroot-qemu-linux.md#接了盘为什么也会等待根设备)。后四组用同一份 Buildroot 镜像[对比盘名、分区和控制台](../docs/routes/buildroot-qemu-linux.md#用同一对镜像复现四种启动结果)。按 `RUN` 分组看证据。挂载成功不能证明能登录，出现提示也不能证明已进入 shell。

设备已经出现却无法读取时，用 `python3 assistant/assistant.py analyze --format linux --input tools/data/qemu-udev-access.txt` 区分[设备打开和工具执行](../docs/problems/linux-driver-no-dev-node.md#设备节点存在却打不开为什么-devvda-报-permission-denied)的报错。分析器只报告单行线索。要核对用户加组前后是否跟踪了同一进程，见 [udev 记录核对](../docs/routes/buildroot-qemu-linux.md#qemu-udev-权限实验)。

服务场景可运行 `python3 assistant/assistant.py analyze --format linux --input tools/data/qemu-systemd-access.txt`。助理分别标记 `dd` 的操作被拒和 `PrivateDevices=yes` 设置。仅有 `No such file or directory` 无法判断服务策略，可用完整报错检索[路径与设备视图的对照](../docs/problems/linux-driver-no-dev-node.md#systemd-服务找不到设备终端却能看到)。核对整组属性和读取结果请用[服务实验回放](../docs/routes/buildroot-qemu-linux.md#qemu-systemd-服务实验)。

BusyBox 若无法打开模块依赖文件，先查[版本目录和依赖索引](../docs/problems/linux-driver-no-dev-node.md#modulesdep-不存在和查不到模块有什么区别)。用 `python3 assistant/assistant.py analyze --format linux --input tools/data/qemu-virtio-hotplug.txt` 定位原错。要比较同一次插入的总线事件、加载动作和节点状态，另用 `python3 tools/qemu_virtio_lab.py --hotplug --replay tools/data/qemu-virtio-hotplug.txt` 核对[四组记录](../docs/routes/buildroot-qemu-linux.md#qemu-热插拔与-mdev-实验)。

遇到 BusyBox 的 `modprobe: module … not found in modules.dep` 时，先保存完整请求。运行 `python3 assistant/assistant.py analyze --format linux --input tools/data/qemu-gpio-events.txt` 可定位三条报错。对照[两组加载失败记录](../docs/problems/linux-driver-no-dev-node.md#gpio-keys-手动加载成功但自动加载失败)，检查其中哪一组仍能按模块名加载。要验证按键事件是否完整，运行 `python3 tools/qemu_gpio_events.py tools/data/qemu-gpio-events.txt`。

遇到 `deferred probe pending` 时，可以把内核原文贴到搜索框，或把日志文件交给助理。站内搜索和命令行搜索会忽略开头形如 `[    5.406544]` 的时间戳，分析日志时仍保留原始行号。

```sh
python3 assistant/assistant.py analyze --format linux --input tools/data/qemu-gpio-probe.txt
```

[ARM64 客体的串口记录](../tools/data/qemu-gpio-probe.txt)中，两次相同的警告对应不同的后续结果。逐段检查 `OBS after` 和 `OBS restored`，再按[五组实验](../docs/problems/linux-driver-no-dev-node.md#deferred-probe-pending-与设备树匹配)区分加载、匹配和资源依赖。文件包含五次独立启动，不能把某一组的成功当成另一组已经恢复。

以下短例用合成输入练习区分不同设备。

```sh
printf '%s\n' 'sensor0 probe error -517' 'sensor0 probe success' 'sensor1 /dev node missing' | python3 assistant/assistant.py analyze --format linux
```

输出标明原始行号。前两条可能是同一设备延迟后重试，最后一条来自另一个设备。看[不同设备的反例](../docs/problems/linux-driver-no-dev-node.md#反例两条消息来自不同设备)，再按[设备号对照](../docs/problems/linux-driver-no-dev-node.md#linux-主机实测sysfs-有设备号为什么-dev-没有节点)核对节点。日志缺少某个标记时，不能反推对应操作没有发生。
