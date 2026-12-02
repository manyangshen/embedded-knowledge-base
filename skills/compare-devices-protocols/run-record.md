# 样例运行记录

日期：2026-12-02 14:18:11 UTC；环境：Linux，3.13.5，Python 标准库；工作目录为仓库根目录。输入与 [example.md](example.md) 一致。

命令：

```sh
python3 skills/compare-devices-protocols/score.py skills/compare-devices-protocols/input.json
```

退出码：0。输出摘要（完整标准输出）：

```text
1. 方案乙: 0.7500
2. 方案甲: 0.7500
敏感性：每次将单项原始权重增加 20%，其余不变并重新归一化；零权重无法按比例扰动。
成本: 第一名 方案甲，发生变化或并列排序变化
速度: 第一名 方案乙，未变化
可靠性: 第一名 方案乙，未变化
```

此记录仅证明主机样例处理结果，不证明目标硬件或完整工程已验证。
