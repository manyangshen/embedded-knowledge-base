# 精确来源问答与检索回归

日期：2026-12-02（UTC）；环境：Python 3 标准库，仓库根目录。输入见 [input.txt](input.txt)，真实标准输出见 [output.txt](output.txt)，各命令退出码均为 0。

```sh
python3 assistant/assistant.py search 'HardFault 定位' --top 3
python3 assistant/assistant.py search '串口偶尔丢字节' --top 3
python3 assistant/assistant.py search 'DMA cache' --top 3
python3 assistant/assistant.py search 'HardFault' --top 3
```

问：HardFault 如何定位？

答：先记录构建 ID、复位原因及目标内核支持的故障现场，核对异常栈是否有效；用与现场匹配的 ELF 和工具链将 PC 符号化，并结合反汇编、寄存器、内存映射与状态位提出可验证假设，再复现并回归。非精确总线错误或栈损坏可能使 PC 不可靠。引用：`ekb-doc-000187` / 原理深入、从地址到可检验假设 / [HardFault 定位深度](../../../docs/deep/hardfault-diagnosis.md)。该文状态为待复核，具体内核和芯片须另核对；这是按来源整理的答案，并非 CLI 自动生成的答案。
