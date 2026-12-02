---
id: "ekb-doc-000025"
title: "STM32实验包"
entity_type: "doc"
content_form: "参考"
aliases: ["STM32实验合集"]
keywords: ["STM32实验包", "进阶知识", "GPIO", "ADC", "UART", "STM32"]
domain: ["嵌入式开发"]
lifecycle: ["学习"]
user_tasks: ["查阅STM32实验包"]
depth: "实践"
platforms: ["STM32"]
versions: [{"component": "目标硬件和软件", "scope": "未知"}]
sources: [{"location": "02-进阶知识/STM32实验包.md", "note": "原文定位；不代表独立验证证据"}]
verification_level: pending
verification: {"status": "待复核", "basis": "适用版本及验证证据尚需复核"}
updated: "2026-12-02"
relations: []
---
# STM32实验包

六个实验固定使用 **STM32F103C8T6、ST-Link SWD、STM32CubeF1 HAL**。每次单独烧录一个完整的 `main.c`，从点灯逐步过渡到读取传感器原始数据。引脚复用、电气条件和芯片勘误参见 [STM32F103 文档入口](https://www.st.com/en/microcontrollers-microprocessors/stm32f103/documentation.html)、[RM0008](https://www.st.com/resource/en/reference_manual/rm0008-.pdf) 和 [ES096](https://www.st.com/resource/en/errata_sheet/es096-stm32f101x8b-stm32f102x8b-and-stm32f103x8b-mediumdensity-device-limitations-stmicroelectronics.pdf)。

## 统一环境与构建

1. 用 STM32CubeIDE 新建 STM32 Project，精确选择 STM32F103C8Tx（C8T6），固件包选 STM32CubeF1；生成默认 HAL 工程。编译器、启动文件、链接脚本、CMSIS、HAL 和 `stm32f1xx_hal_conf.h` 由工程提供；不要另建裸 C 工程。HAL 配置中启用 GPIO、RCC、CORTEX、FLASH，以及各实验使用的 TIM、ADC、UART、I2C 模块，并确保对应 HAL 驱动源文件（含需要的扩展模块）参与构建。保留默认 HAL MSP 文件，外设引脚和时钟由下列代码配置。
2. 把一个实验的代码**完整替换** `Core/Src/main.c`；从构建中排除生成的 `Core/Src/stm32f1xx_it.c`，避免重复定义 SysTick/EXTI 中断函数；其他启动文件和库保留。不要在同一工程同时添加多个实验的 `main`。Build 后用 ST-Link 下载、复位运行。代码从复位默认 HSI 运行，不调用生成的时钟配置；`HAL_Init()` 配置 1 ms SysTick。实际 HSI 精度以手册为准，串口若不稳定先测时钟。
3. 开发板稳定提供 3.3 V 和 GND，BOOT0 接低，ST-Link 的 SWDIO、SWCLK、GND 分别接 PA13、PA14、GND，VTref 接目标板 3.3 V；供电方案按 ST-Link 和板卡说明确认，不要并联不兼容电源。连接外设前断电。不同板卡 PC13 板载 LED 的有无及极性不同，因此实验 1、2 使用外接 LED。
4. 除故障注入特别说明外，所有信号共地；引脚电压、LED 电流、传感器模块电平与供电范围以对应数据手册和板卡原理图为准。串口转换器必须为 3.3 V TTL，绝不可直连 RS-232 电平。

以下实验的报错处理进入死循环；教学中可在 `Error_Handler` 下断点。有关原理参考 [STM32外设全解](STM32外设全解.md)、[中断与DMA](中断与DMA详解.md)、[通信协议](通信协议.md)。

## 实验 1：GPIO 点灯

**目标**：理解推挽输出和延时。

**接线**：PA0 → 1 kΩ 电阻 → LED 正极，LED 负极 → GND；确认所选 LED 在 3.3 V 下的电流满足其自身及 GPIO 限额。

**完整 main.c**：

```c
#include "stm32f1xx_hal.h"

void SysTick_Handler(void) { HAL_IncTick(); }
static void Error_Handler(void) { __disable_irq(); while (1) {} }
int main(void)
{
    GPIO_InitTypeDef g = {0};
    HAL_Init(); __HAL_RCC_GPIOA_CLK_ENABLE();
    HAL_GPIO_WritePin(GPIOA, GPIO_PIN_0, GPIO_PIN_RESET);
    g.Pin = GPIO_PIN_0; g.Mode = GPIO_MODE_OUTPUT_PP; g.Speed = GPIO_SPEED_FREQ_LOW;
    HAL_GPIO_Init(GPIOA, &g);
    while (1) { HAL_GPIO_TogglePin(GPIOA, GPIO_PIN_0); HAL_Delay(500); }
}
```

**预期现象**：LED 约每 0.5 秒翻转一次。

**故障注入练习**：断电后反接 LED，重新上电观察。

**参考答案**：LED 无光；断电恢复极性，测 PA0 波形及 LED 两端电压。

## 实验 2：按键中断

**目标**：用 EXTI 接收下降沿，理解抖动。

**接线**：沿用 PA0 LED；PB0 通过常开按键接 GND，程序启用内部上拉。

**完整 main.c**：

```c
#include "stm32f1xx_hal.h"

void SysTick_Handler(void) { HAL_IncTick(); }
static void Error_Handler(void) { __disable_irq(); while (1) {} }
void EXTI0_IRQHandler(void) { HAL_GPIO_EXTI_IRQHandler(GPIO_PIN_0); }
void HAL_GPIO_EXTI_Callback(uint16_t pin)
{
    if (pin == GPIO_PIN_0) HAL_GPIO_TogglePin(GPIOA, GPIO_PIN_0);
}
int main(void)
{
    GPIO_InitTypeDef g = {0};
    HAL_Init(); __HAL_RCC_GPIOA_CLK_ENABLE(); __HAL_RCC_GPIOB_CLK_ENABLE();
    __HAL_RCC_AFIO_CLK_ENABLE();
    g.Pin = GPIO_PIN_0; g.Mode = GPIO_MODE_OUTPUT_PP; g.Speed = GPIO_SPEED_FREQ_LOW;
    HAL_GPIO_Init(GPIOA, &g); HAL_GPIO_WritePin(GPIOA, GPIO_PIN_0, GPIO_PIN_RESET);
    g.Pin = GPIO_PIN_0; g.Mode = GPIO_MODE_IT_FALLING; g.Pull = GPIO_PULLUP;
    HAL_GPIO_Init(GPIOB, &g);
    HAL_NVIC_SetPriority(EXTI0_IRQn, 2, 0); HAL_NVIC_EnableIRQ(EXTI0_IRQn);
    while (1) { }
}
```

**预期现象**：按下时 LED 翻转；机械抖动可能导致一次按下多次翻转，本例有意不消抖。

**故障注入练习**：注释 HAL_NVIC_EnableIRQ 后重建。

**参考答案**：无回调；检查 PB0 静态/按下电平、EXTI 映射、边沿与 NVIC。恢复后可在主循环定时确认稳定电平再消抖，勿在中断内长时间延时。

## 实验 3：定时器 PWM

**目标**：输出固定占空比并计算周期。

**接线**：沿用 PA0 LED；PA0 为未重映射的 TIM2_CH1，外接 LED 电路不变。

**完整 main.c**：

```c
#include "stm32f1xx_hal.h"

void SysTick_Handler(void) { HAL_IncTick(); }
static void Error_Handler(void) { __disable_irq(); while (1) {} }
int main(void)
{
    GPIO_InitTypeDef g = {0}; TIM_HandleTypeDef tim = {0};
    TIM_OC_InitTypeDef oc = {0};
    HAL_Init(); __HAL_RCC_GPIOA_CLK_ENABLE(); __HAL_RCC_TIM2_CLK_ENABLE();
    g.Pin = GPIO_PIN_0; g.Mode = GPIO_MODE_AF_PP; g.Speed = GPIO_SPEED_FREQ_LOW;
    HAL_GPIO_Init(GPIOA, &g);
    tim.Instance = TIM2; tim.Init.Prescaler = 7999;
    tim.Init.CounterMode = TIM_COUNTERMODE_UP; tim.Init.Period = 999;
    tim.Init.ClockDivision = TIM_CLOCKDIVISION_DIV1; tim.Init.AutoReloadPreload = TIM_AUTORELOAD_PRELOAD_DISABLE;
    if (HAL_TIM_PWM_Init(&tim) != HAL_OK) Error_Handler();
    oc.OCMode = TIM_OCMODE_PWM1; oc.Pulse = 250; oc.OCPolarity = TIM_OCPOLARITY_HIGH;
    oc.OCFastMode = TIM_OCFAST_DISABLE;
    if (HAL_TIM_PWM_ConfigChannel(&tim, &oc, TIM_CHANNEL_1) != HAL_OK) Error_Handler();
    if (HAL_TIM_PWM_Start(&tim, TIM_CHANNEL_1) != HAL_OK) Error_Handler();
    while (1) { }
}
```

**预期现象**：HSI 名义 8 MHz、APB1 不分频时，输出约 1 Hz、25% 高电平；LED 短亮长灭。

**故障注入练习**：把 `oc.Pulse` 改成 0。

**参考答案**：PWM1 高电平占空比变为 0；恢复 250，用示波器测 PA0。时钟分频变化时重新计算频率。

## 实验 4：ADC 采样

**目标**：校准并采集 ADC1 通道 1，通过 UART 输出原始码。

**接线**：PA9（USART1 TX）→ USB 转 TTL RX，PA10（USART1 RX）← USB 转 TTL TX，GND 共地；终端 9600、8N1、无流控。 电位器两端接 3.3 V、GND，滑动端接 PA1；勿使输入超出允许范围。

**完整 main.c**：

```c
#include "stm32f1xx_hal.h"

void SysTick_Handler(void) { HAL_IncTick(); }
static void Error_Handler(void) { __disable_irq(); while (1) {} }
#include <stdio.h>
static UART_HandleTypeDef uart;
static void uart_init(void)
{
    GPIO_InitTypeDef g = {0};
    __HAL_RCC_GPIOA_CLK_ENABLE();
    __HAL_RCC_USART1_CLK_ENABLE();
    g.Pin = GPIO_PIN_9; g.Mode = GPIO_MODE_AF_PP; g.Speed = GPIO_SPEED_FREQ_HIGH;
    HAL_GPIO_Init(GPIOA, &g);
    g.Pin = GPIO_PIN_10; g.Mode = GPIO_MODE_INPUT; g.Pull = GPIO_NOPULL;
    HAL_GPIO_Init(GPIOA, &g);
    uart.Instance = USART1;
    uart.Init.BaudRate = 9600; uart.Init.WordLength = UART_WORDLENGTH_8B;
    uart.Init.StopBits = UART_STOPBITS_1; uart.Init.Parity = UART_PARITY_NONE;
    uart.Init.Mode = UART_MODE_TX_RX; uart.Init.HwFlowCtl = UART_HWCONTROL_NONE;
    uart.Init.OverSampling = UART_OVERSAMPLING_16;
    if (HAL_UART_Init(&uart) != HAL_OK) Error_Handler();
}
static void send_text(const char *s)
{
    while (*s) {
        uint8_t c = (uint8_t)*s++;
        if (HAL_UART_Transmit(&uart, &c, 1, 100) != HAL_OK) Error_Handler();
    }
}
int main(void)
{
    GPIO_InitTypeDef g = {0}; ADC_HandleTypeDef adc = {0};
    ADC_ChannelConfTypeDef ch = {0}; char line[40];
    HAL_Init(); uart_init(); __HAL_RCC_ADC1_CLK_ENABLE();
    __HAL_RCC_ADC_CONFIG(RCC_ADCPCLK2_DIV6);
    g.Pin = GPIO_PIN_1; g.Mode = GPIO_MODE_ANALOG; HAL_GPIO_Init(GPIOA, &g);
    adc.Instance = ADC1; adc.Init.ScanConvMode = ADC_SCAN_DISABLE;
    adc.Init.ContinuousConvMode = DISABLE; adc.Init.DiscontinuousConvMode = DISABLE;
    adc.Init.ExternalTrigConv = ADC_SOFTWARE_START; adc.Init.DataAlign = ADC_DATAALIGN_RIGHT;
    adc.Init.NbrOfConversion = 1;
    if (HAL_ADC_Init(&adc) != HAL_OK) Error_Handler();
    ch.Channel = ADC_CHANNEL_1; ch.Rank = ADC_REGULAR_RANK_1; ch.SamplingTime = ADC_SAMPLETIME_239CYCLES_5;
    if (HAL_ADC_ConfigChannel(&adc, &ch) != HAL_OK) Error_Handler();
    if (HAL_ADCEx_Calibration_Start(&adc) != HAL_OK) Error_Handler();
    while (1) {
        if (HAL_ADC_Start(&adc) != HAL_OK || HAL_ADC_PollForConversion(&adc, 100) != HAL_OK) Error_Handler();
        unsigned long value = HAL_ADC_GetValue(&adc);
        if (HAL_ADC_Stop(&adc) != HAL_OK) Error_Handler();
        snprintf(line, sizeof line, "ADC=%lu\r\n", value); send_text(line); HAL_Delay(500);
    }
}
```

**预期现象**：终端每约 0.5 秒显示 0～4095 范围内的码值，旋转电位器数值随之改变；端点误差以实测及手册为准。

**故障注入练习**：断电后断开 PA1 滑动端，重新上电读取。

**参考答案**：浮空输入可能漂移、跳变或受干扰；恢复连接并测输入、参考电压和源阻抗，检查采样时间。

## 实验 5：UART 收发

**目标**：实现逐字节回显与接收超时处理。

**接线**：PA9（USART1 TX）→ USB 转 TTL RX，PA10（USART1 RX）← USB 转 TTL TX，GND 共地；终端 9600、8N1、无流控。

**完整 main.c**：

```c
#include "stm32f1xx_hal.h"

void SysTick_Handler(void) { HAL_IncTick(); }
static void Error_Handler(void) { __disable_irq(); while (1) {} }
static UART_HandleTypeDef uart;
static void uart_init(void)
{
    GPIO_InitTypeDef g = {0};
    __HAL_RCC_GPIOA_CLK_ENABLE();
    __HAL_RCC_USART1_CLK_ENABLE();
    g.Pin = GPIO_PIN_9; g.Mode = GPIO_MODE_AF_PP; g.Speed = GPIO_SPEED_FREQ_HIGH;
    HAL_GPIO_Init(GPIOA, &g);
    g.Pin = GPIO_PIN_10; g.Mode = GPIO_MODE_INPUT; g.Pull = GPIO_NOPULL;
    HAL_GPIO_Init(GPIOA, &g);
    uart.Instance = USART1;
    uart.Init.BaudRate = 9600; uart.Init.WordLength = UART_WORDLENGTH_8B;
    uart.Init.StopBits = UART_STOPBITS_1; uart.Init.Parity = UART_PARITY_NONE;
    uart.Init.Mode = UART_MODE_TX_RX; uart.Init.HwFlowCtl = UART_HWCONTROL_NONE;
    uart.Init.OverSampling = UART_OVERSAMPLING_16;
    if (HAL_UART_Init(&uart) != HAL_OK) Error_Handler();
}
static void send_text(const char *s)
{
    while (*s) {
        uint8_t c = (uint8_t)*s++;
        if (HAL_UART_Transmit(&uart, &c, 1, 100) != HAL_OK) Error_Handler();
    }
}
int main(void)
{
    uint8_t c;
    HAL_Init(); uart_init(); send_text("Echo ready\r\n");
    while (1) {
        HAL_StatusTypeDef st = HAL_UART_Receive(&uart, &c, 1, 100);
        if (st == HAL_OK) {
            if (HAL_UART_Transmit(&uart, &c, 1, 100) != HAL_OK) Error_Handler();
        } else if (st != HAL_TIMEOUT) { Error_Handler(); }
    }
}
```

**预期现象**：终端显示 Echo ready，发送字符后原样回显；关闭终端本地回显以免看到两份。

**故障注入练习**：终端波特率改为 115200，发送字符。

**参考答案**：波特率不一致可造成乱码或无法解码；恢复 9600 并核对地线、交叉接线、格式与时钟。

## 实验 6：I2C 传感器读取

**目标**：读取 BMP280 芯片 ID 和未补偿温度原始码。

**接线**：BMP280 模块使用与 3.3 V I/O 兼容的供电和电平；PB6→SCL、PB7→SDA、共地。两线各需上拉至 3.3 V；先核对模块是否已有上拉，电阻按总线电容和器件手册选择。CSB 接高以选择 I2C，SDO 接 GND 选 7 位地址 0x76；引脚以模块原理图为准。PA9（USART1 TX）→ USB 转 TTL RX，PA10（USART1 RX）← USB 转 TTL TX，GND 共地；终端 9600、8N1、无流控。

**完整 main.c**：

```c
#include "stm32f1xx_hal.h"

void SysTick_Handler(void) { HAL_IncTick(); }
static void Error_Handler(void) { __disable_irq(); while (1) {} }
#include <stdio.h>
static UART_HandleTypeDef uart;
static void uart_init(void)
{
    GPIO_InitTypeDef g = {0};
    __HAL_RCC_GPIOA_CLK_ENABLE();
    __HAL_RCC_USART1_CLK_ENABLE();
    g.Pin = GPIO_PIN_9; g.Mode = GPIO_MODE_AF_PP; g.Speed = GPIO_SPEED_FREQ_HIGH;
    HAL_GPIO_Init(GPIOA, &g);
    g.Pin = GPIO_PIN_10; g.Mode = GPIO_MODE_INPUT; g.Pull = GPIO_NOPULL;
    HAL_GPIO_Init(GPIOA, &g);
    uart.Instance = USART1;
    uart.Init.BaudRate = 9600; uart.Init.WordLength = UART_WORDLENGTH_8B;
    uart.Init.StopBits = UART_STOPBITS_1; uart.Init.Parity = UART_PARITY_NONE;
    uart.Init.Mode = UART_MODE_TX_RX; uart.Init.HwFlowCtl = UART_HWCONTROL_NONE;
    uart.Init.OverSampling = UART_OVERSAMPLING_16;
    if (HAL_UART_Init(&uart) != HAL_OK) Error_Handler();
}
static void send_text(const char *s)
{
    while (*s) {
        uint8_t c = (uint8_t)*s++;
        if (HAL_UART_Transmit(&uart, &c, 1, 100) != HAL_OK) Error_Handler();
    }
}
int main(void)
{
    GPIO_InitTypeDef g = {0}; I2C_HandleTypeDef bus = {0};
    uint8_t id, config = 0x27, raw[3]; char line[80];
    const uint16_t addr = (uint16_t)(0x76U << 1);
    HAL_Init(); uart_init(); __HAL_RCC_GPIOB_CLK_ENABLE(); __HAL_RCC_I2C1_CLK_ENABLE();
    g.Pin = GPIO_PIN_6 | GPIO_PIN_7; g.Mode = GPIO_MODE_AF_OD;
    g.Speed = GPIO_SPEED_FREQ_HIGH; HAL_GPIO_Init(GPIOB, &g);
    bus.Instance = I2C1; bus.Init.ClockSpeed = 100000; bus.Init.DutyCycle = I2C_DUTYCYCLE_2;
    bus.Init.OwnAddress1 = 0; bus.Init.AddressingMode = I2C_ADDRESSINGMODE_7BIT;
    bus.Init.DualAddressMode = I2C_DUALADDRESS_DISABLE; bus.Init.OwnAddress2 = 0;
    bus.Init.GeneralCallMode = I2C_GENERALCALL_DISABLE; bus.Init.NoStretchMode = I2C_NOSTRETCH_DISABLE;
    if (HAL_I2C_Init(&bus) != HAL_OK) Error_Handler();
    HAL_Delay(100);
    if (HAL_I2C_Mem_Read(&bus, addr, 0xD0, I2C_MEMADD_SIZE_8BIT, &id, 1, 100) != HAL_OK) Error_Handler();
    if (id != 0x58) { send_text("Unexpected sensor ID\r\n"); Error_Handler(); }
    if (HAL_I2C_Mem_Write(&bus, addr, 0xF4, I2C_MEMADD_SIZE_8BIT, &config, 1, 100) != HAL_OK) Error_Handler();
    HAL_Delay(100);
    while (1) {
        if (HAL_I2C_Mem_Read(&bus, addr, 0xFA, I2C_MEMADD_SIZE_8BIT, raw, 3, 100) != HAL_OK) Error_Handler();
        unsigned long temp_raw = ((unsigned long)raw[0] << 12) | ((unsigned long)raw[1] << 4) | (raw[2] >> 4);
        snprintf(line, sizeof line, "ID=0x%02X temp_raw=%lu\r\n", (unsigned)id, temp_raw);
        send_text(line); HAL_Delay(500);
    }
}
```

**预期现象**：终端显示 ID=0x58 和变化的 20 位温度原始码；它不是摄氏度，需读取校准系数并按数据手册补偿才能得到温度。

**故障注入练习**：断电后将 SDO 改接高，恢复供电。

**参考答案**：地址变为 0x77，原地址 0x76 不应答；改代码地址或恢复接线，核对上拉、CSB、电源、时序及 ACK。

传感器寄存器、地址和补偿公式见 [Bosch BMP280 数据手册](https://www.bosch-sensortec.com/media/boschsensortec/downloads/datasheets/bst-bmp280-ds001.pdf)。I2C HAL 参数使用左移一位的地址；上面读取的是 BMP280 温度原始寄存器而非 BME280 的完整环境数据。
