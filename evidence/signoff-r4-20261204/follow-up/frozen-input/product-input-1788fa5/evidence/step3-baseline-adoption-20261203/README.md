# v2 基线与候选布线写回（2026-12-03，未完成）

输入是业务提交 `e4dbdc6eba6faba9a750e94c81f73b2baa97c7ab`。用户指定基线已另存 `requirements/v2.md` 和工程 `board-config.json`。其给出的 2 项 DRC 与前轮实际保存的 27 项报告不一致；本次对该试布重新检查仍为 27，详见 `../step3-edge-pin-audit-20261203/edge-drc.json`。没有隐去前 18 项连接器错误或 9 项线宽错误。

## 产品 PCB 写回和检查

将 `../step3-edge-pin-audit-20261203/edge-trial.kicad_pcb` 写入产品，随后以 `add_candidate_ground.py` 添加并填充 In1、In3、In6 的 `/GND` 候选区，边界坐标为 (1,1)–(99,79) mm；板框仍为 (0,0)–(100,80) mm。这些只是候选铜区：自动布线占用所有铜层，不能保证地铜连通和连续性，不是已确认的电源/信号层设计。路由 DSN 内缩法、限定矩形板的脚本和原路由器日志仍在上一轮证据中。本轮未更改原理图或 0.2 mm 规则。

KiCad 10.0.8 的产品 DRC 27 错误、0 警告、1 未连接、原理图一致性 0，细节见 `product-drc.json`。18 项是 J15/J2 焊盘净距 0.199 mm 对 0.200 mm，公开能力、不同阻焊/铜厚条件、TE 器件网页及未获板厂/正式封装批准的限制见 `../step3-continuation-20261203/README.md` 和 `clearance-pairs.csv`。其余 9 项是 0.100–0.150 mm 以下限 0.200 mm 的线宽（本报告实际 0.120–0.150 mm）。独立副本中把 9 段加宽至 0.200 mm 后仍是 27 项错误：18 项原净距加 9 项走线至异网焊盘净距不足；`widen-trial-drc.json`，该加宽未写回。未连接为 J15.139 至 J2.31 `/PCIE0_RX1_P`。五类 DRC 被忽略，名称在 JSON 中，不能称为全检查通过。

ERC 未改动原理图，仍 172 错误、14 警告（167 未连接、4 无驱动、1 电源无驱动；13 库警告、1 离网格）。逐项位置和未完成处置见 `../step3-edge-pin-audit-20261203/erc-items.csv`，J15 262 个编号和当前网表状态见该目录 `j15-pins.csv`；这些条目未获得豁免，不能通过随意标 no-connect 或添加 PWR_FLAG 假清零。ERC 有四类检查被忽略，名称见 `product-erc.json`。

`reference_screen.py` 对 PCIe 线段以不大于 0.1 mm 间距抽样，检查至少一个相邻铜层有已填 `/GND` 区；`reference-screen.json` 为 FAIL，诸如 F.Cu 144/469、In1.Cu 0/1926、B.Cu 102/285 点被覆盖。此筛查不检查地铜连通、整条线宽、焊盘、过孔回流、差分耦合或阻抗，既不能证明 SI，也不是平面签核。必须重新规划地/电源层、扇出和高速布线。

## 检查用导出及软件

`NOT_FOR_FAB/` 有 8 铜层、阻焊、丝印、锡膏、板框 Gerber、PTH/NPTH 钻孔、BOM、贴装坐标。生成命令及日志为 `export-review-only.sh`、`export.log`。仅核对文件存在和 KiCad 报告：72 个 PTH、8 个 NPTH；BOM/坐标仅有 J15/J2 和 8 个电容，四个孔在 BOM 中不属于元件。未独立解析所有层、钻孔、坐标和 BOM 几何，也未完成叠层、封装、装配和板厂审查，因此**不是完整复核，也不是制造包**。它们随源一起保存，仅供排查，后续设计变更必须重新导出。

`software/capture_stream.py` 是主机可测的 stdin 字节记录工具；CRC 重读及独占创建有测试。它不包含采集驱动、设备树、固件或可启动镜像，不能代替目标板功能测试。

当前依然缺少 12 V 输入与 5 V/3.3 V 电源树、保护/时序和去耦、USB/ESD、时钟/复位、PERST/CLKREQ、UART/GPIO 排针、2280 固定及逐针连接/NC 设计。v1 只给出 30 W 输入预算，未给出各轨电流或时序数值，不能从中推导为真实电气额定值；必须取得所选模块、SSD 及稳压器资料并验证。候选布线必须在电路补齐后重做；尚无完整工程 GUI 重载、可启动 BSP、板级主功能测试、SI/PI、完整制造复核或实板证据。投板需用户确认，本轮没有投板、推送或建 PR。

复查：`export-review-only.sh` 为导出命令；`tests.log` 记录主机测试；`SHA256SUMS` 记录本轮源文件和导出散列。`reference_screen.py` 退出 1 是筛查失败的预期结果。仅 CLI 网表导出及 pcbnew 加载，不等于整工程 GUI 验证。
