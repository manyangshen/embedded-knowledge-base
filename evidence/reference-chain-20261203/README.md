# 直线链增强实验（2026-12-03）

基线：知识库 `f2201a3` 的试件和脚本；KiCad CLI 与 pcbnew 10.0.8。用 `kicad-cli pcb drc --refill-zones --severity-all --exit-code-violations --format json` 重填原始 moved-void，DRC 0 项、未连接 0、退出 0，报告 [baseline-drc.json](baseline-drc.json)。原脚本对原板退出 1：缺铜 1.400 mm²、x=35.000…39.000 mm（同一结果也见已存 [host-check](../pcb-engineering-20261203/host-check.txt)）。在宿主桌面 KiCad 10.0.8 打开 moved-void 并以 B 重填，观察到线段及窗口；未保存该 GUI 填铜。DRC 与检查器使用独立 CLI 命令和重新填铜，避免依赖缓存。

`make_cases.py` 在副本中把 CLK_DEMO 拆为同网同层同宽的两段；除目标线段外的铜形不变。`run.sh` 对 [旧脚本](check-before.py) 与本库当前脚本运行，原始退出码与输出见 [results.txt](results.txt)：

| 场景 | 原脚本 | 增强后 | 补充 |
|---|---|---|---|
| x=30 分段，窗口缺铜 | 2 未支持 | 1；x=35…39，1.400 mm² | 同原单段 |
| x=24 分段，窗口缺铜 | 2 未支持 | 1；x=35…39，1.400 mm² | 改变分段位置 |
| 完整参考面、分段 | 2 未支持 | 0；缺铜 0 | 同规则 |
| 线中 1 mm 真断口 | 2 未支持 | 2 未知 | DRC 退出 5、1 项未连接，见 [gap-drc.json](gap-drc.json) |
| 非水平分支 | 2 未支持 | 2 未知 | 不判通过 |

重放脚本逐项核对退出码、缺铜面积和范围、未知原因，以及断口的 DRC 和未连接计数。全部符合预期时整组退出 0，任一项不符时整组退出 1。请在临时副本运行，脚本会更新 `results.txt` 和 `gap-drc.json`，并在标准错误报告不符的用例。

检查器排序区间并验证线段的精确端点相接，无间隙、重叠、换层、宽度变化或非水平线；有多于两个同网焊盘亦返回未知。仍不验证焊盘接触、参考铜全局连通或同网铜区上的隐含分支；DRC/连通性是独立必要条件。相同 x 包围盒和面积不等价于 SI 签核。`run.sh` 从仓库根路径可运行；`make_cases.py` 用所归档原始输入生成副本，默认不会修改原板。

## 真实工程试用

[归档的 J3 工程](../pcb-engineering-20261203/j3/jetson-modified-project.tar.gz)内 PCB 的 SHA-256 `ab493f0cdee6d82049a39461fb06b983105c14a6ec0004c1db24afa465b7b806`。选 `/M.2/M2_E_UART_TX`，UUID `24c91787-37a5-48e3-8a4b-d7a0099c929a`，F.Cu (114.850,93.650)→(117.000,93.650) mm，宽 0.150 mm，R22.8→J1.32，网内仅此一条直线。按 [real-rule.json](real-rule.json) 排除端点各 0.1 mm；In1.Cu 上有 12 个符合名称/网络的 GND 区，不能满足唯一参考区条件，故实际[输出](real-output.txt)为 **2，无法判定**。这段符合走线几何，参考区条件未满足；没有筛选或合并铜区来伪造命中，也未证明整条通道或回流合格。需实现并验证多区物理并集及全局地连接后再试。
