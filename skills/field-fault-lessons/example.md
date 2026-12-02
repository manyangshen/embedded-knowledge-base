# 任务样例

## 输入材料

以下内容与同目录输入文件一致；在仓库根目录执行本 Skill 命令。数据为合成示例。

[input.json](input.json)：

```json
{
  "faults": [
    {
      "id": "F01",
      "category": "通信",
      "root_cause": "接线",
      "symptom": "偶发无应答",
      "evidence": "现场波形与端子检查记录 F01"
    },
    {
      "id": "F02",
      "category": "通信",
      "root_cause": "未知",
      "symptom": "周期性超时",
      "evidence": "日志 F02，根因待复核"
    },
    {
      "id": "F03",
      "category": "供电",
      "root_cause": "接线",
      "symptom": "上电复位",
      "evidence": "端子压降记录 F03"
    }
  ]
}
```

## 验收依据

生成 F01 至 F03 的复盘骨架；通信 2、供电 1；接线 2、未知 1；总计 3。退出码 0 表示处理成功。
