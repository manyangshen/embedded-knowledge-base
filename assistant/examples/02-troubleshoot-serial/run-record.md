# 串口排障演示回归

日期：2026-12-02（UTC）；环境：Python 3 标准库，仓库根目录。输入为 [input.txt](input.txt) 中的模拟反馈，完整真实输出见 [output.txt](output.txt)；退出码 0。

```sh
python3 assistant/assistant.py demo-troubleshoot
```

各轮引用 `ekb-fault-000001` 的[串口偶尔丢字节诊断路径](../../../docs/diagnosis/serial-byte-loss.md)；模拟数据不代表真实设备或修复验证通过。
