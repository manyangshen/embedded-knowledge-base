# 样例运行记录

日期：2026-12-02 14:18:11 UTC；环境：Linux，3.13.5，Python 标准库；工作目录为仓库根目录。输入与 [example.md](example.md) 一致。

命令：

```sh
python3 skills/analyze-boot-crash-log/fault.py --cfsr 0x00008200 --hfsr 0x40000000 --bfar 0x20001000 --mmfar 0x00000000
```

退出码：0。输出摘要（完整标准输出）：

```text
CFSR=0x00008200
  位 9 PRECISERR: 检查故障指令及有效 BFAR
  位 15 BFARVALID: BFAR 有效
HFSR=0x40000000
  位 30 FORCED: 检查 CFSR 中升级的可配置故障
BFAR=0x20001000: 有效
MMFAR=0x00000000: 有效位未置位，不能据此定位
结合堆叠 PC/LR、构建符号、复位原因和现场日志；不可仅凭故障位断定根因。
```

此记录仅证明主机样例处理结果，不证明目标硬件或完整工程已验证。
