# 任务样例：建外设驱动并验证时序

## 输入材料

以下内容与 [input.json](input.json) 完全一致；保存文件后运行技能中的命令。

```json
{"i2c":{"clock_hz":8000000,"target_hz":100000,"divisors":[40,80,160],"setup_ns":300,"min_setup_ns":250,"hold_ns":100,"min_hold_ns":80},"spi":{"clock_hz":8000000,"target_hz":2000000,"divisors":[2,4,8],"setup_ns":40,"min_setup_ns":50,"hold_ns":30,"min_hold_ns":20},"uart":{"clock_hz":8000000,"target_hz":115200,"divisors":[68,69,70],"max_error_percent":2}}
```

## 验收依据

I2C 为 100000 Hz 且两项时间合格；SPI 为 2000000 Hz，建立时间不合格；UART 使用分频 69，误差约 +0.644%，合格。 命令退出码为 0 表示输入已处理；该样例不证明实际硬件或完整任务通过。
