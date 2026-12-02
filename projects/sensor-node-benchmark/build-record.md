# 主机构建、故障注入及恢复记录

日期：2026-12-02；环境：Linux x86_64，GCC `gcc (Debian 14.2.0-19) 14.2.0`，GNU Make 4.4.1。在项目目录执行 `make clean && make test`，编译命令为 `gcc -std=c11 -Wall -Wextra -Werror -pedantic -O2 src/main.c -o build/sensor-node-benchmark`；所有断言与无效参数检查通过，命令退出码 0。随后逐项单独执行（同一运行内先故障后恢复）：

```text
$ ./build/sensor-node-benchmark none
baseline sensor=valid sample=42 frame=valid received=3 queued=0
exit=0
$ ./build/sensor-node-benchmark uart-loss
fault=uart-loss sent=3 received=2 frame=invalid
recovery=uart-loss sent=3 received=3 frame=valid sample=42
exit=0
$ ./build/sensor-node-benchmark i2c-error
fault=i2c-error sensor=invalid enqueued=0
recovery=i2c-error sensor=valid sample=42 frame=valid
exit=0
$ ./build/sensor-node-benchmark queue-full
fault=queue-full queued=2 dropped=1 policy=drop-new
recovery=queue-full drained=10,20,40 queued=0 dropped=1
exit=0
```

故障、恢复均为固定输入的主机模拟；未验证实际总线、板卡、驱动或现场恢复。
