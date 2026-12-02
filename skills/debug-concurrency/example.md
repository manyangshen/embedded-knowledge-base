# 任务样例：排查并发和实时性问题

## 输入材料

以下内容与 [input.json](input.json) 完全一致；保存文件后运行技能中的命令。

```json
{"tasks":[{"name":"采样","priority":1,"period":5,"execution":1,"deadline":5,"blocking":0.5},{"name":"处理","priority":2,"period":10,"execution":2,"deadline":10,"blocking":1}]}
```

## 验收依据

采样阻塞上界 0.5、响应时间 1.5；处理阻塞上界 1、响应时间 4；两者不超过截止期。 命令退出码为 0 表示输入已处理；该样例不证明实际硬件或完整任务通过。
