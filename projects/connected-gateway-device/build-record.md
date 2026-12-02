# 主机构建和测试记录

- 日期：2026-12-02 UTC；环境：Linux 6.18.54-instabox x86_64，GCC (Debian 14.2.0-19) 14.2.0，GNU Make 4.4.1。
- 起始位置：本项目目录；先运行 `gcc --version` 确认版本，再执行 `make clean && make && ./test_runner`。
- 实际编译命令：

```sh
gcc -std=c11 -Wall -Wextra -Werror -pedantic -O2 -Isrc src/gateway.c tests/main.c -o test_runner -lm
```

- 测试标准输出：

```text
网关测试通过：MQTT 编解码与异常帧、OTA 失败/掉电回滚和确认
```

- 编译退出码：0；测试退出码：0。编译无警告；范围仅为主机模拟，无目标平台代码或目标编译。
