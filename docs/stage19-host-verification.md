# 阶段 19 批次 1：主机验证记录

时间：2026-12-02 22:05–22:06 UTC；Linux，Python 3.13.5，gcc (Debian 14.2.0-19) 14.2.0。

## 独立 C 示例

命令：`python3 tools/verify_stage19_examples.py`，退出码 0。脚本从登记文档提取每篇首个完整主机 C 程序（编译链接页按文中三个文件分别编译并链接），以 C11、`-Wall -Wextra -Werror` 编译，逐项运行并比较固定预期输出，临时产物保存在临时目录。以下为实际输出；字符串内 `\n` 表示换行。仅验证所选样例，未验证文档全部内容、设备或目标系统。

```text
gcc (Debian 14.2.0-19) 14.2.0
Flags: gcc -std=c11 -Wall -Wextra -Werror [-pthread] example.c -o example -lm
ekb-doc-000001 | 00-宝宝教学/C 语言最小够用集.md | gcc=0 run=0 | stdout='Hello 0\nHello 1\nHello 2\n'
ekb-doc-000008 | 01-基础知识/C语言进阶要点.md | gcc=0 run=0 | stdout='4660\n'
ekb-doc-000010 | 01-基础知识/操作系统概念.md | gcc=0 run=0 | stdout='counter=20000\n'
ekb-doc-000011 | 01-基础知识/数字电路.md | gcc=0 run=0 | stdout='0 0 AND=0 XOR=0\n0 1 AND=0 XOR=1\n1 0 AND=0 XOR=1\n1 1 AND=1 XOR=0\nedge 0: state=1\nedge 1: state=1\nedge 2: state=2\nedge 3: state=3\n'
ekb-doc-000012 | 01-基础知识/数据结构.md | gcc=0 run=0 | stdout='full rejects: 1\n0 1 2 3 \n'
ekb-doc-000013 | 01-基础知识/模拟电路.md | gcc=0 run=0 | stdout='unloaded=1.500 V, tau=0.001000 s, fc=159.15 Hz\n'
ekb-doc-000014 | 01-基础知识/编译链接与启动流程.md | gcc=0 run=0 | stdout='5\n'
ekb-doc-000015 | 01-基础知识/计算机组成原理.md | gcc=0 run=0 | stdout='big=4660 little=13330 acc=5\n'
ekb-doc-000016 | 02-进阶知识/Bootloader与OTA.md | gcc=0 run=0 | stdout='trial rollback and confirmation: ok\n'
ekb-doc-000017 | 02-进阶知识/CAN总线详解.md | gcc=0 run=0 | stdout='higher priority standard ID: 0x120\n'
ekb-doc-000018 | 02-进阶知识/FOC电机控制入门.md | gcc=0 run=0 | stdout='d=1.000 q=0.000\n'
ekb-doc-000020 | 02-进阶知识/GUI与LVGL.md | gcc=0 run=0 | stdout='0 1 9 8\n'
ekb-doc-000021 | 02-进阶知识/Linux驱动.md | gcc=0 run=0 | stdout='42\n'
ekb-doc-000024 | 02-进阶知识/STM32外设全解.md | gcc=0 run=0 | stdout='1000.00\n'
ekb-doc-000026 | 02-进阶知识/TCPIP与网络编程.md | gcc=0 run=0 | stdout='hello\n'
ekb-doc-000027 | 02-进阶知识/USB协议与枚举.md | gcc=0 run=0 | stdout='device descriptor header: length=18 type=1\n'
ekb-doc-000028 | 02-进阶知识/中断与DMA详解.md | gcc=0 run=0 | stdout='produced=5 consumed=4 overrun=3\n'
ekb-doc-000029 | 02-进阶知识/传感器融合.md | gcc=0 run=0 | stdout='0.0098\n0.0194\n0.0288\n0.0380\n0.0471\n'
ekb-doc-000030 | 02-进阶知识/信号处理.md | gcc=0 run=0 | stdout='0.2000\n0.3600\n0.4880\n0.5904\n0.6723\n'
ekb-doc-000031 | 02-进阶知识/可靠性与EMC.md | gcc=0 run=0 | stdout='wait\n'
ekb-doc-000032 | 02-进阶知识/控制算法.md | gcc=0 run=0 | stdout='0.600\n0.700\n0.800\n0.900\n1.000\n'
ekb-doc-000033 | 02-进阶知识/文件系统.md | gcc=0 run=0 | stdout='1\n'
ekb-doc-000034 | 02-进阶知识/时钟树与低功耗模式.md | gcc=0 run=0 | stdout='average = 0.1398 mA\n'
ekb-doc-000035 | 02-进阶知识/电机控制.md | gcc=0 run=0 | stdout='0.2\n0.4\n0.6\n0.8\n1.0\n'
ekb-doc-000036 | 02-进阶知识/电源与低功耗.md | gcc=0 run=0 | stdout='0.110 mA\n'
ekb-doc-000037 | 02-进阶知识/通信协议.md | gcc=0 run=0 | stdout='valid=1\n'
ekb-doc-000038 | 02-进阶知识/链接脚本与内存布局.md | gcc=0 run=0 | stdout='initialized=42 zeroed=0\n'
ekb-doc-000040 | 03-企业级项目全流程/PCB设计规范清单.md | gcc=0 run=0 | stdout='review required: board outline\nreview required: DRC\nreview required: BOM\nreview required: fabrication files\n'
ekb-doc-000044 | 03-企业级项目全流程/固件版本管理与发布流程.md | gcc=0 run=0 | stdout='firmware version: 0.1.0-demo\n'
ekb-doc-000054 | 03-企业级项目全流程/量产测试与产线烧录.md | gcc=0 run=0 | stdout='serial=DEMO-001 result=PASS\n'
ekb-doc-000107 | 08-工具链与调试/HardFault定位实战.md | gcc=0 run=0 | stdout='simulated PC: 0x1234\n'
ekb-doc-000115 | 08-工具链与调试/示波器与逻辑分析仪实战.md | gcc=0 run=0 | stdout='period=0.002000 s frequency=500.0 Hz\n'
ekb-doc-000120 | 索引/学习路线图.md | gcc=0 run=0 | stdout='basics\nperipherals\nproject\nreview\n'
ekb-doc-000121 | 索引/术语表.md | gcc=0 run=0 | stdout='GPIO: general-purpose input/output\n'
PASS: 34/34
```

## README 模拟与工具示例

在仓库根目录分别执行 README 的三条命令：

```text
$ python3 assistant/assistant.py search '串口偶尔丢字节' --top 3
退出码 0；首条：ekb-fault-000001 / 分支决策表 / docs/diagnosis/serial-byte-loss.md
$ python3 assistant/assistant.py demo-troubleshoot
退出码 0；输出四轮，使用模拟日志、检查结果和对照结果，依次引用缺什么信息、分支决策表、可执行实验、修复后验证。
$ python3 assistant/assistant.py tool stack-analysis --input assistant/examples/03-tool-stack/input.su --out /tmp/ekb-stage19-stack-report.txt
退出码 0；报告 144 B parse 超限、64 B worker 未超单帧阈值、32 B irq 未超单帧阈值。
```

README 的 `simulated` 仅反映排障演示；栈报告不代表总栈或目标验证。检索入口跳过整个 `eval/` 目录。

## 保持 pending 的实体及原因

下列实体未找到本次可直接独立运行且与实体对应的主机示例证据，或其任务需要目标条件；逐组列出原因，不排除将来补充主机模型或走查。即使可以提出验证方案，也不能把方案当作执行结果。

### 导航、索引或项目列表；未发现与该实体直接对应的可独立执行示例（17）

- `ekb-doc-000002` [README](../00-宝宝教学/README.md)
- `ekb-doc-000009` [README](../01-基础知识/README.md)
- `ekb-doc-000022` [README](../02-进阶知识/README.md)
- `ekb-doc-000041` [README](../03-企业级项目全流程/README.md)
- `ekb-doc-000058` [README](../04-面试题库/README.md)
- `ekb-doc-000075` [README](../05-问题速查/README.md)
- `ekb-doc-000087` [README](../06-开源项目索引/README.md)
- `ekb-doc-000088` [RTOS项目](../06-开源项目索引/RTOS项目.md)
- `ekb-doc-000089` [完整项目](../06-开源项目索引/完整项目.md)
- `ekb-doc-000090` [工具项目](../06-开源项目索引/工具项目.md)
- `ekb-doc-000091` [驱动项目](../06-开源项目索引/驱动项目.md)
- `ekb-doc-000093` [README](../07-国产芯片/README.md)
- `ekb-doc-000111` [README](../08-工具链与调试/README.md)
- `ekb-doc-000118` [README](../索引/README.md)
- `ekb-doc-000119` [全局索引](../索引/全局索引.md)
- `ekb-doc-000122` [知识图谱](../索引/知识图谱.md)
- `ekb-doc-000123` [验收审计](../索引/验收审计.md)

### 概念或操作步骤缺少可独立运行的本次示例及对应走查记录；相关目标条件尚需提供（4）

- `ekb-doc-000003` [什么是嵌入式](../00-宝宝教学/什么是嵌入式.md)
- `ekb-doc-000004` [单片机是什么](../00-宝宝教学/单片机是什么.md)
- `ekb-doc-000005` [开发环境搭建](../00-宝宝教学/开发环境搭建.md)
- `ekb-doc-000007` [看懂数据手册的方法](../00-宝宝教学/看懂数据手册的方法.md)

### 示例依赖 STM32 HAL、目标工程和板卡；本次无目标执行证据（2）

- `ekb-doc-000006` [点亮第一个LED](../00-宝宝教学/点亮第一个LED.md)
- `ekb-doc-000025` [STM32实验包](../02-进阶知识/STM32实验包.md)

### 涉及 RTOS 内核、移植和板级驱动；片段或步骤不构成可直接运行的主机示例（2）

- `ekb-doc-000019` [FreeRTOS](../02-进阶知识/FreeRTOS.md)
- `ekb-doc-000023` [RT-Thread](../02-进阶知识/RT-Thread.md)

### 工程流程、案例或模板依赖实际项目和交付资料；无本次可独立执行示例记录（13）

- `ekb-doc-000039` [PCB设计](../03-企业级项目全流程/PCB设计.md)
- `ekb-doc-000042` [原理图设计](../03-企业级项目全流程/原理图设计.md)
- `ekb-doc-000043` [固件开发](../03-企业级项目全流程/固件开发.md)
- `ekb-doc-000045` [开源案例拆解](../03-企业级项目全流程/开源案例拆解.md)
- `ekb-doc-000046` [打样焊接](../03-企业级项目全流程/打样焊接.md)
- `ekb-doc-000047` [方案选型](../03-企业级项目全流程/方案选型.md)
- `ekb-doc-000048` [模板集](../03-企业级项目全流程/模板集.md)
- `ekb-doc-000049` [测试验证](../03-企业级项目全流程/测试验证.md)
- `ekb-doc-000050` [版本管理与文档](../03-企业级项目全流程/版本管理与文档.md)
- `ekb-doc-000051` [端到端示例项目-智能环境监测仪](../03-企业级项目全流程/端到端示例项目-智能环境监测仪.md)
- `ekb-doc-000052` [系统调试](../03-企业级项目全流程/系统调试.md)
- `ekb-doc-000053` [量产交付](../03-企业级项目全流程/量产交付.md)
- `ekb-doc-000055` [需求分析](../03-企业级项目全流程/需求分析.md)

### 面试题与作答模板；无可独立运行程序或实际作答走查记录（10）

- `ekb-doc-000056` [C语言](../04-面试题库/C语言.md)
- `ekb-doc-000057` [Linux](../04-面试题库/Linux.md)
- `ekb-doc-000059` [RTOS](../04-面试题库/RTOS.md)
- `ekb-doc-000060` [STM32](../04-面试题库/STM32.md)
- `ekb-doc-000061` [模拟面试套题](../04-面试题库/模拟面试套题.md)
- `ekb-doc-000062` [硬件基础](../04-面试题库/硬件基础.md)
- `ekb-doc-000063` [通信协议](../04-面试题库/通信协议.md)
- `ekb-doc-000064` [项目深挖](../04-面试题库/项目深挖.md)
- `ekb-doc-000065` [项目深挖模板](../04-面试题库/项目深挖模板.md)
- `ekb-doc-000066` [高频题速记卡](../04-面试题库/高频题速记卡.md)

### 故障排查卡依赖具体故障和目标观察；无本次执行或对应模拟走查记录（19）

- `ekb-doc-000067` [ADC读数跳变](../05-问题速查/ADC读数跳变.md)
- `ekb-doc-000068` [CAN通信失败](../05-问题速查/CAN通信失败.md)
- `ekb-doc-000069` [DMA传输错误](../05-问题速查/DMA传输错误.md)
- `ekb-doc-000070` [Flash写入失败](../05-问题速查/Flash写入失败.md)
- `ekb-doc-000071` [HardFault](../05-问题速查/HardFault.md)
- `ekb-doc-000072` [I2C无应答](../05-问题速查/I2C无应答.md)
- `ekb-doc-000073` [OTA升级变砖](../05-问题速查/OTA升级变砖.md)
- `ekb-doc-000074` [PWM无输出](../05-问题速查/PWM无输出.md)
- `ekb-doc-000076` [USB枚举失败](../05-问题速查/USB枚举失败.md)
- `ekb-doc-000077` [下载失败](../05-问题速查/下载失败.md)
- `ekb-doc-000078` [串口乱码](../05-问题速查/串口乱码.md)
- `ekb-doc-000079` [功耗异常](../05-问题速查/功耗异常.md)
- `ekb-doc-000080` [堆栈溢出](../05-问题速查/堆栈溢出.md)
- `ekb-doc-000081` [故障排查模板](../05-问题速查/故障排查模板.md)
- `ekb-doc-000082` [晶振不起振](../05-问题速查/晶振不起振.md)
- `ekb-doc-000083` [电源纹波大](../05-问题速查/电源纹波大.md)
- `ekb-doc-000084` [症状索引](../05-问题速查/症状索引.md)
- `ekb-doc-000085` [看门狗复位](../05-问题速查/看门狗复位.md)
- `ekb-doc-000086` [程序跑飞](../05-问题速查/程序跑飞.md)

### 器件选型和兼容性依赖具体型号、SDK 与目标板；无可独立执行示例（11）

- `ekb-doc-000092` [APM32](../07-国产芯片/APM32.md)
- `ekb-doc-000094` [兆易GD32](../07-国产芯片/兆易GD32.md)
- `ekb-doc-000095` [全志](../07-国产芯片/全志.md)
- `ekb-doc-000096` [华大HC32](../07-国产芯片/华大HC32.md)
- `ekb-doc-000097` [博流BL616与BL808](../07-国产芯片/博流BL616与BL808.md)
- `ekb-doc-000098` [沁恒CH32](../07-国产芯片/沁恒CH32.md)
- `ekb-doc-000099` [灵动MM32](../07-国产芯片/灵动MM32.md)
- `ekb-doc-000100` [玄铁T-Head](../07-国产芯片/玄铁T-Head.md)
- `ekb-doc-000101` [瑞芯微](../07-国产芯片/瑞芯微.md)
- `ekb-doc-000102` [芯源CW32](../07-国产芯片/芯源CW32.md)
- `ekb-doc-000103` [雅特力AT32](../07-国产芯片/雅特力AT32.md)

### 工具与目标调试流程依赖实际工程、配置或硬件；无本次可独立执行示例记录（10）

- `ekb-doc-000104` [GCC与Makefile](../08-工具链与调试/GCC与Makefile.md)
- `ekb-doc-000105` [GDB](../08-工具链与调试/GDB.md)
- `ekb-doc-000106` [Git规范](../08-工具链与调试/Git规范.md)
- `ekb-doc-000108` [Keil](../08-工具链与调试/Keil.md)
- `ekb-doc-000109` [OpenOCD](../08-工具链与调试/OpenOCD.md)
- `ekb-doc-000110` [PlatformIO](../08-工具链与调试/PlatformIO.md)
- `ekb-doc-000112` [STM32CubeMX](../08-工具链与调试/STM32CubeMX.md)
- `ekb-doc-000113` [串口工具](../08-工具链与调试/串口工具.md)
- `ekb-doc-000114` [示波器](../08-工具链与调试/示波器.md)
- `ekb-doc-000116` [逻辑分析仪](../08-工具链与调试/逻辑分析仪.md)

### 诊断步骤需要特定故障、目标设备和测量，未有本次对应的执行或模拟证据（3）

- `ekb-fault-000002` [stale-data-after-optimization](../docs/diagnosis/stale-data-after-optimization.md)
- `ekb-fault-000003` [device-random-reboot](../docs/diagnosis/device-random-reboot.md)
- `ekb-fault-000006` [low-power-wake-peripheral](../docs/diagnosis/low-power-wake-peripheral.md)

合计：91 个 `pending` 实体。
