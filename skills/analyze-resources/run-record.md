# 样例运行记录

日期：2026-12-02 14:18:11 UTC；环境：Linux，3.13.5，Python 标准库；工作目录为仓库根目录。输入与 [example.md](example.md) 一致。

命令：

```sh
python3 skills/analyze-resources/stack.py --limit 100 skills/analyze-resources/input.su
```

退出码：0。输出摘要（完整标准输出）：

```text
144 B main.c:20:1:parse [dynamic,bounded] 超限；动态栈带编译器上界，仍需核实调用链（skills/analyze-resources/input.su:2）
64 B main.c:10:1:worker [static] 未超单帧阈值（skills/analyze-resources/input.su:1）
32 B main.c:30:1:irq [static] 未超单帧阈值（skills/analyze-resources/input.su:3）
单帧排序不是任务总栈：需叠加调用链、递归、中断嵌套、上下文及库函数并在目标上验证。
```

此记录仅证明主机样例处理结果，不证明目标硬件或完整工程已验证。
