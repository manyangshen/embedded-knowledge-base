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

## 阶段 19：I2C 零保持时间下限

日期：2026-12-02 22:05 UTC；Linux、Python 3.13.5。依据 [NXP UM10204 Rev. 7.0 Table 11](https://www.nxp.com/docs/en/user-guide/UM10204.pdf) 第 44 页：普通 I2C 器件在 Standard、Fast、Fast-mode Plus 的 `tHD;DAT` 最小值列为 0。注 [1] 定义测量，注 [2] 对前两种模式要求 SCL 下降到 0.3 VDD 以下之后 SDA 才进入不确定区间，并讨论不能观察 SCL 下降沿的控制器；注 [3] 还约束最大保持时间和时钟拉伸情形。CBUS 兼容控制器的特殊要求另列，不能将零值外推至所有器件、模式或规范；还须核查具体器件要求及实测波形。

以 `input.json` 为基础，仅将 `i2c.min_hold_ns` 和 `i2c.hold_ns` 设为 0，在 `/tmp/ekb-i2c-zero.json` 执行：

```text
$ python3 skills/build-peripheral-driver/timing.py /tmp/ekb-i2c-zero.json
I2C: 分频=80, 频率=100000.000 Hz，频率合格
  setup: 300 ns，最低 250 ns，合格
  hold: 0 ns，最低 0 ns，合格
  注意：零下限须结合 UM10204 表注、具体器件要求及实际波形核验；此处仅比较数值。
SPI: 分频=4, 频率=2000000.000 Hz，频率合格
  setup: 40 ns，最低 50 ns，不合格
  hold: 30 ns，最低 20 ns，合格
UART: 分频=69, 波特率=115942.029, 误差=+0.644%, 合格
退出码 0
```

```text
$ python3 skills/build-peripheral-driver/test_timing.py
test_i2c_zero_hold_limit_and_measurement (__main__.TimingTest.test_i2c_zero_hold_limit_and_measurement) ... ok
test_invalid_hold_limits (__main__.TimingTest.test_invalid_hold_limits) ... ok
test_other_limits_remain_positive (__main__.TimingTest.test_other_limits_remain_positive) ... ok
test_positive_hold_still_compared (__main__.TimingTest.test_positive_hold_still_compared) ... ok

Ran 4 tests in 0.116s
OK
退出码 0
```

这些是数值比较和输入校验的主机测试，并不验证电气波形、所有表注或具体器件的时序。
