---
id: "ekb-doc-000006"
title: "点亮第一个 LED：STM32F103C8T6 + ST-LINK"
entity_type: "doc"
content_form: "教程"
aliases: ["STM32点亮第一个LED"]
keywords: ["点亮第一个 LED：STM32F103C8T6 + ST-LINK", "宝宝教学", "GPIO", "STM32", "LED", "调试"]
domain: ["嵌入式开发"]
lifecycle: ["学习", "开发"]
user_tasks: ["学习点亮第一个 LED：STM32F103C8T6 + ST-LINK"]
depth: "入门"
platforms: ["STM32F103C8T6"]
versions: [{"component": "目标硬件和软件", "scope": "未知"}]
sources: [{"location": "00-宝宝教学/点亮第一个LED.md", "note": "原文定位；不代表独立验证证据"}]
verification_level: pending
verification: {"status": "待复核", "basis": "适用版本及验证证据尚需复核"}
updated: "2026-12-02"
relations: [{"type": "used_by", "target": "ekb-skill-000012", "evidence": "skills/teach-experiment/SKILL.md#先读什么：引用本知识文档作为任务前阅读"}]
---
# 点亮第一个 LED：STM32F103C8T6 + ST-LINK

目标：外接红色 LED 每约 0.5 秒切换亮灭，约 1 秒一个周期。高电平亮。无需寻找例程；下面给出应用的完整 `main.c`，其余启动文件、HAL 和中断文件由 CubeMX 生成。本教程为设计步骤，尚未在你的板卡上实测。

## 准备与接线

- STM32F103C8T6 最小系统板（引出 PA0、SWDIO/PA13、SWCLK/PA14、GND、3.3V 和 NRST），ST-LINK/V2，USB 数据线，面包板、导线、红色 LED、1 kΩ 电阻、万用表。板卡版本不统一，使用引脚标记并核对原理图，不使用板载 LED。
- 工具基线：STM32CubeIDE 1.15.1（内置 CubeMX 6.11.1）、STM32CubeF1 固件包 1.8.6，IDE 自带编译器和 ST-LINK GDB server；通过 IDE 的固件包管理器安装并在工程选择该版本。获取安装包可能需要 ST 账号及网络。安装后在 Help > About 和工程 `.ioc` 中核对版本；不要将不同版本界面当作完全相同。见 [ST 版本说明](https://community.st.com/stm32-mpus-software-development-tools-138/stm32cubeide-1-15-1-released-132090)、[F1 包](https://github.com/STMicroelectronics/STM32CubeF1/blob/master/version-license.txt)及 [STM32F103C8 数据手册](https://www.st.com/resource/en/datasheet/stm32f103c8.pdf)。
- 板卡用其标明的 USB 供电入口供电；确认该板自带稳压和 USB 供电线路。若板卡没有此电路，改用合适的受控 3.3 V 电源接 3.3V 与 GND。**勿把 5 V 接到 3.3V 脚**。不要把调试器参考电压脚当作电源输出。

断电接线：

| ST-LINK/V2 CN3 信号 | 板卡 | 用途 |
| --- | --- | --- |
| SWDIO（7） | PA13 / SWDIO | 双向调试数据 |
| SWCLK（9） | PA14 / SWCLK | 调试时钟 |
| GND（如 4） | GND | 共地 |
| VAPP / VTref（1 或 2） | 3.3V | 目标电压检测，输入到调试器 |
| NRST（15，可选） | NRST | 复位连接，建议接上 |

以[官方 ST-LINK/V2 手册](https://www.st.com/resource/en/user_manual/um1075-stlink-v2-in-circuit-debugger-stlink-v2-1-stlink-v2-ct-stlink-v3-pg00061083.pdf)核对连接器编号；不同仿制下载器针脚可能不同，不可照搬编号。LED 接线：`PA0 → 1 kΩ → LED 正极（通常长脚）→ LED 负极 → GND`。这是约束电流的示例电阻；按 LED 正向压降和 GPIO 电气限值复核。上电后测板卡 3.3V 对 GND，确认电压符合芯片和板卡规格。BOOT0 置低，从用户 Flash 启动。

## 创建与配置工程

1. 打开 IDE，File → New → STM32 Project，在 MCU/MPU Selector 搜索并选择 `STM32F103C8Tx`，命名 `LedFirst`，Finish。提示初始化外设时选择使用默认配置。
2. 打开 `.ioc`：System Core → SYS 的 Debug 选 **Serial Wire**，保留 PA13/PA14。点击 PA0 选 **GPIO_Output**；GPIO 设置 Output Push Pull、No pull、Low speed、初始 Low。
3. RCC 保持 HSI；Clock Configuration 选择 HSI 为 SYSCLK，不用外部晶振或 PLL，保持默认分频。SYS timebase 为 SysTick。Project Manager 的 Toolchain/IDE 选 STM32CubeIDE、固件包选 1.8.6；生成代码并允许打开工程。
4. 将 `Core/Src/main.c` **完整替换**为下文，其他生成文件保留，特别是 `stm32f1xx_it.c` 中调用 `HAL_IncTick()` 的 SysTick_Handler。再次生成可能覆盖此文件，重新生成后需恢复下文。

```c
#include "main.h"

static void SystemClock_Config(void);
static void MX_GPIO_Init(void);
void Error_Handler(void);

int main(void)
{
    HAL_Init();
    SystemClock_Config();
    MX_GPIO_Init();
    while (1) {
        HAL_GPIO_TogglePin(GPIOA, GPIO_PIN_0);
        HAL_Delay(500);
    }
}

static void SystemClock_Config(void)
{
    RCC_OscInitTypeDef osc = {0};
    RCC_ClkInitTypeDef clk = {0};
    osc.OscillatorType = RCC_OSCILLATORTYPE_HSI;
    osc.HSIState = RCC_HSI_ON;
    osc.HSICalibrationValue = RCC_HSICALIBRATION_DEFAULT;
    osc.PLL.PLLState = RCC_PLL_NONE;
    if (HAL_RCC_OscConfig(&osc) != HAL_OK) Error_Handler();
    clk.ClockType = RCC_CLOCKTYPE_HCLK | RCC_CLOCKTYPE_SYSCLK |
                    RCC_CLOCKTYPE_PCLK1 | RCC_CLOCKTYPE_PCLK2;
    clk.SYSCLKSource = RCC_SYSCLKSOURCE_HSI;
    clk.AHBCLKDivider = RCC_SYSCLK_DIV1;
    clk.APB1CLKDivider = RCC_HCLK_DIV1;
    clk.APB2CLKDivider = RCC_HCLK_DIV1;
    if (HAL_RCC_ClockConfig(&clk, FLASH_LATENCY_0) != HAL_OK) Error_Handler();
}

static void MX_GPIO_Init(void)
{
    GPIO_InitTypeDef gpio = {0};
    __HAL_RCC_GPIOA_CLK_ENABLE();
    HAL_GPIO_WritePin(GPIOA, GPIO_PIN_0, GPIO_PIN_RESET);
    gpio.Pin = GPIO_PIN_0;
    gpio.Mode = GPIO_MODE_OUTPUT_PP;
    gpio.Pull = GPIO_NOPULL;
    gpio.Speed = GPIO_SPEED_FREQ_LOW;
    HAL_GPIO_Init(GPIOA, &gpio);
}

void Error_Handler(void)
{
    __disable_irq();
    while (1) { }
}
```

## 构建、烧录和观察

1. 保存后 Project → Build Project；确认 Console 最终 `0 errors`，生成 `Debug/LedFirst.elf`。警告也应阅读；失败时不烧旧文件。
2. 板和 ST-LINK 分别连接 USB，上电测量 3.3V，再运行 Run → Debug，选择 STM32 Cortex-M C/C++ Application，调试接口 SWD、目标 ST-LINK；首次按向导创建配置。下载成功后按 Resume 运行。也可停止调试、按板卡 Reset 独立运行。
3. 外接 LED 亮约 0.5 秒、灭约 0.5 秒，循环；HSI 和软件延时精度有限。将 `500` 改为 `250`，重新构建下载，预期切换更快。用万用表观察 PA0 对地电压变化；用示波器可测周期。

## 10 个故障点

| 现象 | 验证和处理 |
| --- | --- |
| 1. 无法编译 | 看第一条错误、路径和行号；确认完整替换 `main.c`、已生成工程与 F1 HAL。 |
| 2. 找不到固件包 | 在包管理器安装 1.8.6，检查网络、许可和 `.ioc` 包版本后重新生成。 |
| 3. 电脑找不到 ST-LINK | 换可传数据 USB 线与端口；检查操作系统驱动或 Linux 设备权限。 |
| 4. 无法连接目标 | 测 3.3V 和共地，核 SWDIO/SWCLK、VTref；降低 SWD 频率，接 NRST 后尝试 connect under reset。 |
| 5. 下载成功却不运行 | 确认 BOOT0 低、目标型号和下载的 ELF；停止调试后复位，检查供电。 |
| 6. LED 始终不亮 | 查外接 LED 极性、串联电阻与 PA0 接线，用表量 PA0；勿将电源灯当作实验灯。 |
| 7. LED 始终亮 | 确认并非接在常供电上，检查程序是否运行到循环、PA0 是否翻转。 |
| 8. 只切换一次 | 检查生成的 SysTick_Handler 是否调用 HAL_IncTick，调试观察 HAL_Delay 是否返回。 |
| 9. 闪烁速度不对 | 核对下载了新 ELF、`HAL_Delay` 参数及 HSI 时钟配置；示波器实测。 |
| 10. 调试时停在错误处理或复位 | 看调用栈、供电与复位线，检查时钟配置和固件包版本；记录后逐项验证。 |

仍有问题，使用[排查模板](../05-问题速查/故障排查模板.md)记录，再查[下载失败](../05-问题速查/下载失败.md)和 [STM32 外设原理](../02-进阶知识/STM32外设全解.md)。
