# 设计决策冻结（第五轮，2026-12-05）

依据：NVIDIA DG-10931-001 v1.5、P3760/P3768 参考设计、M.2 规范与器件公开数据手册。本文件冻结第五轮选型与接口决策；第四轮冻结项（GPIO02/03 最小外设、UART 引脚、GPIO00 作 VBUS 检测、未分配 MPIO 作 NC、SSD ALERT# 作 NC 仅带内 NVMe、SUSCLK 主机时钟、SSD 电源包络、POWER_EN/SHUTDOWN_REQ#/SYS_RESET# 时序）继续有效。

## 电源

- 5V 稳压：TI TPS54561BDDA buck，受保护 12V 输入降压至 5V 供全部 VDD_IN 引脚。器件额定 5A；模块 15W 级负载约 3A@5V，电流裕量充足。固定 5V 方案按第四轮决策省略 MODULE_ID 上拉。
- 3.3V 受控 SSD 电源：TI TPS54561BDDA buck 产生 3.3V，AO4407A P-MOS 功率开关加 2N7002 栅极驱动构成受控开关；使能由 74HC00 与门产生，条件为 SYS_RESET# 释放且 POWER_EN 有效，满足“复位释放后才给 SSD 上电”的时序。SSD 包络冻结为 M.2 2280 PCIe NVMe、3.3V±5%、最大 2.5A（8.25W）；最终 SSD 型号由产品负责人选定，必须落入该包络且支持仅带内 NVMe 管理（ALERT# 作 NC）。
- POWER_EN 时序：74HC74 锁存，以 5V 电源良好信号 PG_5V 为时钟置位 POWER_EN，SHUTDOWN_REQ# 拉低时异步清零立即撤下 POWER_EN，符合 DG 的关机时序要求。突然掉电时 VDD_IN 保持 >3.0V 至少 10ms 为实板验证项。
- 逻辑 3.3V：Microchip MCP1703-3.3 LDO 供 HC 逻辑与电平转换。
- 功率预算（设计预算，非实测）：12V 输入预算 30W；5V 支路约 15W、SSD 支路不大于 8.25W，计入变换损耗后仍在预算内。电流与温升须实板验证。
- 12V 输入地回路：原理图为公共 GND；布局要求冻结为 12V 输入负极、保护与稳压器回流、SoM 与 SSD GND 均接实心地平面（现有 PCB 的 In1/In5/In6 GND 区），在 PCB 集成阶段落实并复核。

## USB0 恢复接口

- 连接器：Molex 1050170001 USB 2.0 Micro-B（J4），器件模式，J15.109/.111 为 D-/D+。
- ESD：USBESD4 器件保护 D+/D-/VBUS 线路。
- VBUS 检测与防反灌：外部 VBUS 经 100k/47k 分压接 J15.87（USB0_VBUS_DETECT，GPIO00）。5V 输入时检测点约 1.60V，适配 1.8V 检测域（原 100k/100k 输出 2.5V 超域，已修正）。100k 串联电阻把模块侧向 VBUS 的反灌电流限制在约 50µA 以内。复位释放时拉低 FORCE_RECOVERY# 进入恢复（第四轮决策）。

## UART 与 GPIO

- UART：J15.99 TX、J15.101 RX，经 TXB0102 电平转换（模块侧 1.8V、外接 3.3V）接调试头 J5。
- GPIO：仅保留 J15.124 GPIO02、J15.126 GPIO03，经 TXB0102 接 J5；GPIO05/06 按 DG 表 14-1 作 NC（第四轮冻结，本轮保持）。
- 软件 pinmux：设备树须将上述引脚复用为 UART 与 GPIO 功能，属软件阶段交付物，不再是硬件未决项；投板后随软件联调验证。

## SSD 时钟

- SUSCLK：SG-210SCD 32.768kHz 振荡器由受控 SSD 电源（3V3_SSD）供电，经 33Ω 串联阻尼接 J2.68，参考 P3768 独立振荡器做法；SSD 断电时时钟同步停止。
