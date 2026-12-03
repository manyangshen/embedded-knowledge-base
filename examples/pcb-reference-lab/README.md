# 参考铜检查试件及证据

这些文件来自教学实验包 `~/pcb-lab-pack/pcb-lab`，原始试件与脚本为实验制作；原始历史报告记载 KiCad 10.0.8 结果。`moved-void` 是独立变体，唯一轮廓差异见 `variant.diff`；它保留旧缓存覆铜，必须重新填充。`run-attempt.txt` 记录 2026-12-03 本机实际尝试：KiCad 和 pcbnew 缺失，变体尚未执行成功。

在安装 KiCad 10.0.8、同版本 Python pcbnew 和官方封装库的环境下，从本目录执行：

```sh
kicad-cli version
kicad-cli pcb drc --refill-zones --severity-all --exit-code-violations --format json -o moved-void.drc.json moved-void.kicad_pcb
/usr/bin/python3 check_reference.py moved-void.kicad_pcb --rule rule.json
```

变体预测 DRC 0、几何检查 1，缺铜面积 1.400 mm²，x=35…39 mm；这是预测，尚无本次工具运行结果。保存版本、退出码和完整报告，并按[规则](../../docs/deep/pcb-reference-continuity.md)解释覆盖边界。运行会生成未跟踪的报告，避免将其误作已验证结果。
