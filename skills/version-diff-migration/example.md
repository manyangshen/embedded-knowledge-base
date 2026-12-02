# 任务样例

## 输入材料

以下内容与同目录输入文件一致；在仓库根目录执行本 Skill 命令。数据为合成示例。

[old.conf](old.conf)：

```text
BAUD=9600
#define BUFFER_SIZE 64
LEGACY=1
```

[new.conf](new.conf)：

```text
BAUD=115200
#define BUFFER_SIZE 64
FEATURE=1
```

## 验收依据

BAUD 修改、FEATURE 新增、LEGACY 删除，BUFFER_SIZE 无变更；共 3 项并带风险提示。退出码 0 表示比较成功。
