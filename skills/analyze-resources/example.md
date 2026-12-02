# 任务样例：分析 RAM、Flash、栈与执行时间

## 输入材料

以下内容与 [input.su](input.su) 完全一致；保存文件后运行技能中的命令。

```text
main.c:10:1:worker	64	static
main.c:20:1:parse	144	dynamic,bounded
main.c:30:1:irq	32	static
```

## 验收依据

144 B 的 parse 排首位并告警、64 B 的 worker 与 32 B 的 irq 未超单帧阈值；提示调用链及动态栈限制。 命令退出码为 0 表示输入已处理；该样例不证明实际硬件或完整任务通过。
