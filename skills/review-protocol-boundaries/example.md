# 任务样例

## 输入材料

以下内容与同目录输入文件一致；在仓库根目录执行本 Skill 命令。数据为合成示例。

[input.json](input.json)：

```json
{
  "frames": [
    {
      "name": "值下界",
      "hex": "01 00 00 20",
      "observed": "接受"
    },
    {
      "name": "值上界",
      "hex": "f7 64 46 6b",
      "observed": "接受"
    },
    {
      "name": "值越界",
      "hex": "01 65 c0 0b",
      "observed": "拒绝"
    },
    {
      "name": "地址越界",
      "hex": "00 14 01 bf",
      "observed": "拒绝"
    },
    {
      "name": "CRC 损坏",
      "hex": "01 00 00 00",
      "observed": "拒绝"
    },
    {
      "name": "截断",
      "hex": "01",
      "observed": "拒绝"
    },
    {
      "name": "错误处理示例",
      "hex": "01 65 40 2b",
      "observed": "接受"
    }
  ]
}
```

## 验收依据

值上下界有效；值和地址越界、CRC 损坏、截断被识别；错误处理示例显示不一致。退出码 0 只表示完成检查。
