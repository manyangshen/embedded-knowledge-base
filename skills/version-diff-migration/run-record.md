# 样例运行记录

- 日期：2026-12-02（UTC）
- 环境：Linux，3.13.5，Python 标准库
- 工作目录：仓库根目录
- 命令：`python3 skills/version-diff-migration/diff.py skills/version-diff-migration/old.conf skills/version-diff-migration/new.conf`
- 退出码：0

## 输出摘要

```text
修改 BAUD：9600 → 115200；风险：确认行为、持久数据和回退兼容性
新增 FEATURE：1；风险：确认默认值与兼容性
删除 LEGACY：1；风险：检查引用与替代项
变更项：3；风险标记为待人工评估，未展开宏或条件编译。
```

运行结果仅覆盖该样例，目标实现及完整任务仍需单独验证。
