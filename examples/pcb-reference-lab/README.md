# 参考铜检查试件及证据

`moved-void.kicad_pcb` 将原教学缺口由 x=28…32 移到 x=35…39 mm（差异见 `variant.diff`）。文件可能保留旧缓存覆铜，须先重填。2026-12-03 使用 KiCad/pcbnew **10.0.8** 实际运行：重填后 DRC 零违规、零未连接，退出 0；原检查器返回 1，报告缺铜 **1.400 mm²、x=35.000…39.000 mm**。该结果不是预测；检查器不输出 y 范围。见[本轮结果及输入](../../evidence/reference-chain-20261203/README.md)和[四组 replay 与工程证据](../../evidence/pcb-engineering-20261203/README.md)。历史缺工具的尝试仅反映当时环境。

```sh
kicad-cli version
kicad-cli pcb drc --refill-zones --severity-all --exit-code-violations --format json -o /tmp/moved-void.drc.json moved-void.kicad_pcb
/path/to/kicad-python check_reference.py moved-void.kicad_pcb --rule rule.json
```

检查器重新填铜，支持 F.Cu 上同网、同宽、水平共线且首尾严格相接的直线链和唯一指定 In1.Cu GND 铜区；发现缺铜退出 1，完全覆盖退出 0，不能判定退出 2。必须另做 DRC/连通性检查；脚本不证明端点连接、地的全局连通、实际叠层、差分、过孔回流、阻抗或 SI。两端引出排除长度由规则指定，投影仅覆盖线宽正下方。面积和 x 包围盒不区分多个缺口。真实工程存在多铜区、分支、弧或换层时不能将未知当通过。
