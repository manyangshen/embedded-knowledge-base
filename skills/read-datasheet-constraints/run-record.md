# 样例运行记录

日期：2026-12-02 14:18:11 UTC；环境：Linux，3.13.5，Python 标准库；工作目录为仓库根目录。输入与 [example.md](example.md) 一致。

命令：

```sh
python3 skills/read-datasheet-constraints/constraints.py skills/read-datasheet-constraints/input.csv
```

退出码：0。输出摘要（完整标准输出）：

```text
建立时间: min=100 ns, 实际=120, 裕量=20 ns, 合格；来源=手册表7
电源电压: max=3.6 V, 实际=3.3, 裕量=0.3 V, 合格；来源=手册表4
保持时间: min=50 ns, 实际=40, 裕量=-10 ns, 不合格；来源=手册表7
```

此记录仅证明主机样例处理结果，不证明目标硬件或完整工程已验证。
