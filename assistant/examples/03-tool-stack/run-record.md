# 栈分析工具回归

日期：2026-12-02（UTC）；环境：Python 3 标准库，仓库根目录；退出码 0。[input.txt](input.txt) 说明任务，[input.su](input.su) 是输入，真实标准输出见 [output.txt](output.txt)，报告见 [stack-report.txt](stack-report.txt)。

```sh
python3 assistant/assistant.py tool stack-analysis --input assistant/examples/03-tool-stack/input.su --out assistant/examples/03-tool-stack/stack-report.txt
```

报告中 `parse` 的 144 B 超过 100 B 阈值，动态有界栈仍需核实调用链。此示例不验证任务总栈或目标硬件。
