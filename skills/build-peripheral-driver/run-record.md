# 样例运行记录

日期：2026-12-02 14:18:11 UTC；环境：Linux，3.13.5，Python 标准库；工作目录为仓库根目录。输入与 [example.md](example.md) 一致。

命令：

```sh
python3 skills/build-peripheral-driver/timing.py skills/build-peripheral-driver/input.json
```

退出码：0。输出摘要（完整标准输出）：

```text
I2C: 分频=80, 频率=100000.000 Hz，频率合格
  setup: 300 ns，最低 250 ns，合格
  hold: 100 ns，最低 80 ns，合格
SPI: 分频=4, 频率=2000000.000 Hz，频率合格
  setup: 40 ns，最低 50 ns，不合格
  hold: 30 ns，最低 20 ns，合格
UART: 分频=69, 波特率=115942.029, 误差=+0.644%, 合格
```

此记录仅证明主机样例处理结果，不证明目标硬件或完整工程已验证。
