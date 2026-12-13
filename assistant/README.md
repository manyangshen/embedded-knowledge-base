# 嵌入式知识库最小助理

本入口以 Python 3 标准库扫描仓库 Markdown，提供带定位的关键词检索、串口排障模拟和 GCC 单函数栈占用工具入口。不安装第三方依赖；在仓库根目录执行以下命令。检索到的文档仍须根据其平台、版本、验证状态和证据判断适用性。

## 索引与评分

每次启动子命令时扫描 Markdown 文件，读取顶部 front matter 中的 `id`、`title`、`aliases`、`keywords`、`platforms`、可选的 `requires` 和 `verification.status`，并按 Markdown 标题切分正文小节（跳过代码块中的标题）。未迁移的文档使用标题或文件名，缺失 ID、平台和状态时明确显示未知。解析器支持仓库现用的标量、行内及分行字符串数组和行内或分行的验证状态，不是通用 YAML 解析器。`.git`、`.venv`、`node_modules`、`__pycache__` 目录不扫描。

检索建词表前排除题集、历史评分和助理样例运行记录，保留工程验证材料与 Skill 的运行记录。具体路径和复查方法见[检索语料边界](../eval/README.md#检索语料边界)。这项过滤不限制直接读取仓库文件。

英文和数字按词边界匹配，中文按连续子串及二元组匹配；加入 UART/串口、DMA、HardFault、NACK、cache 及丢字节等内置别名，并匹配各文档的元数据别名。标题和别名的命中权重高于关键词及正文；中文二元组只提供有限加分，单独一个二元组不足以构成命中。对声明 `requires` 的案例，如果问题明确否定其中必要条件，则不返回该案例；未提及条件不会视为否定。此规则只识别紧邻术语的常见否定表达，不构成完整语义理解。同分按路径排序。每个结果给出匹配原因、平台、按路径归类的内容类型、验证状态、ID、小节、路径和下一步。缺少 ID 时不会编造；零结果退出码为 0，并提示更换关键词及查看[覆盖矩阵](../docs/coverage-matrix.md)。

### 按小节标题查找

要找读过的小节，优先粘贴完整标题。检索会统一英文大小写、中英文冒号、逗号、圆括号和中英文之间的空格；不会把英文词边界、正负号或版本小数点抹掉。归一化后至少 8 个字符、全库唯一且能摘录正文的小节优先。标题短、重名或没有正文时，仍按常规相关性排序。

自然提问不等于查标题。对于“主题：说明”形式的标题，问题中还需包含完整长主题，去掉主题后，另有连续 3 个汉字命中说明或 4 个汉字命中正文，才考虑优先显示唯一候选。单个二元组、联想出的别名不能触发这个规则；明确排除的工具和文档前提仍受原有限制。这只是词面证据，无法覆盖所有换序或改写，也不能证明故障原因。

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

输出包含引用文档和小节、适用条件、当前判断、缺失证据及成本最低的下一次验证。报错原文和相关配置项使用有限规则匹配；未知文本给出通用补证建议。CSV 若有 `firmware,hardware,observed,returns,window_start,window_end` 表头，则按[返修分组工具](../docs/decisions/repair-analysis.md#示例记录合成数据)验证并描述各组及总体比例；其他结构只报告行列数并要求字段解释。输入格式错误或空输入退出 2，成功处理退出 0 不代表诊断正确或测试通过。规则不理解所有否定、格式及上下文；配置片段不能代替最终构建结果，比例不能证明因果关系。请去除密钥及敏感信息并人工核对引用。
