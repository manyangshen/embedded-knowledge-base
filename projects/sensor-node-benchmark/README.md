# 传感器节点故障注入基准

这是确定性的主机 C 教学模型：传感器采样 → 两项 FIFO → 串口帧接收。它不连接真实 I2C、UART 或传感器，不测吞吐、时序、功耗或物理故障率。源码与断言在 [src/main.c](src/main.c)，实际构建、各开关及恢复输出在[运行记录](build-record.md)。

## 构建和运行

需要 GCC、Make；在本目录运行：

```sh
make clean
make test
./build/sensor-node-benchmark uart-loss
./build/sensor-node-benchmark i2c-error
./build/sensor-node-benchmark queue-full
```

`none` 为正常基线；每个故障开关独立运行，在同一进程里先注入、检查异常，再关闭故障并验证恢复；成功返回 0，断言失败返回 1，无效参数返回 2。`make test` 运行基线、三种故障以及无效参数检查。模型固定输入以保证结果可复现，并非性能基准。

| 开关与观测 | 恢复和判据 | 知识分支及工具 |
| --- | --- | --- |
| `uart-loss`：丢弃 3 字节帧中的数据字节，接收 2 字节，帧无效 | 去掉丢字节开关，重发同一样本；接收 3 字节且帧有效 | [串口分支判据](../../docs/problems/uart-layer-loss.md#分支判据)、[串口分层诊断脚本](../../docs/problems/uart-layer-loss.md#可运行诊断脚本)、[逻辑分析仪](../../08-工具链与调试/逻辑分析仪.md) |
| `i2c-error`：模拟读取值单比特出错，值与反码不匹配，拒绝入队 | 去掉注入，读取 42 并入队、出队和发送有效帧 | [I2C 分支判据](../../docs/problems/i2c-speedup-read-errors.md#分支判据)、[上升时间计算工具](../../docs/problems/i2c-speedup-read-errors.md#证据材料上升时间计算)、[逻辑分析仪](../../08-工具链与调试/逻辑分析仪.md) |
| `queue-full`：容量 2，第三项丢弃并计数 | 消费第一项后再入队，按 10、20、40 排空，丢弃计数保留为 1 | [分层观测](../../docs/problems/uart-layer-loss.md#分层观测)、[串口分层诊断脚本](../../docs/problems/uart-layer-loss.md#可运行诊断脚本)、[网络分层与队列判据](../../docs/problems/network-disconnect-send-fail.md#分支判据) |

串口帧为标记、数值、反码；接收函数按长度及反码检查。I2C 反码是本模型假设，不能假定真实传感器提供这种校验；反码也不能检测所有错误。UART 恢复是测试驱动显式重发，不是自动重试协议；队列恢复是测试驱动模拟消费，不是并发调度或真实链路发送。脚本和仪器作为进一步定位的工具，不是此模型的自动诊断结果。实际产品须根据器件协议、波形、采集端及应用计数器确认故障层次并做同条件回归。
