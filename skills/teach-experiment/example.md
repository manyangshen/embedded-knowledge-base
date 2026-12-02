# 任务样例

## 输入材料

以下内容与同目录输入文件一致；在仓库根目录执行本 Skill 命令。数据为合成示例。

[questions.json](questions.json)：

```json
{
  "questions": [
    {
      "id": "Q1",
      "question": "测量 GPIO 电平前先确认什么？",
      "choices": {
        "A": "量程和共地",
        "B": "直接接高压"
      },
      "answer": "A",
      "explanation": "确认量程、参考地及安全连接。"
    },
    {
      "id": "Q2",
      "question": "LED 不亮时应先做什么？",
      "choices": {
        "A": "直接提高供电",
        "B": "核对供电、极性和限流"
      },
      "answer": "B",
      "explanation": "先核对电路和供电，避免损坏器件。"
    }
  ]
}
```

[answers.json](answers.json)：

```json
{
  "Q1": "A",
  "Q2": "A"
}
```

## 验收依据

Q1 正确、Q2 错误，输出两题讲解要点及得分 1/2。退出码 0 表示评分完成。
