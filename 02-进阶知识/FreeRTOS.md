---
id: "ekb-doc-000019"
title: "FreeRTOS"
entity_type: "doc"
content_form: "参考"
aliases: []
keywords: ["FreeRTOS", "进阶知识", "中断", "RTOS", "UART", "GCC"]
domain: ["嵌入式开发"]
lifecycle: ["学习"]
user_tasks: ["查阅FreeRTOS"]
depth: "实践"
platforms: ["通用"]
versions: [{"component": "目标硬件和软件", "scope": "未知"}]
sources: [{"location": "02-进阶知识/FreeRTOS.md", "note": "原文定位；不代表独立验证证据"}]
verification_level: pending
verification: {"status": "待复核", "basis": "适用版本及验证证据尚需复核"}
updated: "2026-12-02"
relations: []
---
# FreeRTOS

FreeRTOS 内核提供任务调度、队列、信号量和定时器；中断和任务之间交接数据时，必须使用允许在对应上下文调用的 API。调度配置、端口与中断优先级限制应以实际内核版本和移植层为准。

## 场景：中断接收串口字节，任务解析

**背景**：串口中断持续接收数据，解析工作不能长期占用中断；当任务处理不过来时需要能观察到丢失。

**方案**：初始化时创建字节队列；中断只入队并按需请求切换，解析任务阻塞等待。队列容量由最大突发、消费速率和可用 RAM 测量确定。队列满时下例丢弃该字节；生产系统应增加适合该平台的溢出计数和帧重同步策略。

**代码**：以下为集成片段，`uart_read_byte()`、硬件中断清除及中断名由板级驱动提供；在启动调度器之前创建队列，检查任务创建返回值。中断优先级须满足所用移植层调用 FromISR API 的要求。

```c
#include "FreeRTOS.h"
#include "queue.h"
#include "task.h"
#include <stdint.h>

static QueueHandle_t rx_queue;
extern uint8_t uart_read_byte(void);
extern void parse_byte(uint8_t byte);

int rx_init(void)
{
    rx_queue = xQueueCreate(32, sizeof(uint8_t)); /* 演示容量 */
    return rx_queue != NULL;
}

void uart_rx_isr(void)
{
    BaseType_t wake = pdFALSE;
    uint8_t byte = uart_read_byte();
    if (xQueueSendFromISR(rx_queue, &byte, &wake) != pdPASS) {
        /* 队列满：记录溢出并让解析器重新同步，具体实现由平台提供 */
    }
    portYIELD_FROM_ISR(wake); /* 宏签名依移植层调整 */
}

void rx_task(void *arg)
{
    uint8_t byte;
    (void)arg;
    for (;;) {
        if (xQueueReceive(rx_queue, &byte, portMAX_DELAY) == pdPASS)
            parse_byte(byte);
    }
}
```

**验证**：先关闭接收中断直至队列与任务就绪，再用已知序列检验顺序；暂停消费制造队列满，观察溢出与恢复；在目标负载下测队列峰值、处理延迟和任务栈高水位。具体 API 与移植层参见 [FreeRTOS 内核仓库](https://github.com/FreeRTOS/FreeRTOS-Kernel)。

## 扩展：任务调度与同步

### 原理细节

处于就绪态的最高优先级任务可以运行；阻塞任务等待时间、队列或其他事件，不占用处理器。抢占、同优先级时间片和时钟节拍的行为受内核配置影响。优先级表达紧迫性而不是执行频率，长期运行且不阻塞的高优先级任务可能饿死低优先级任务。

### 时序与实施流程

生产者取得数据后发送队列，消费者阻塞等待并在收到后处理；有界队列满时必须明确丢弃、等待还是覆盖策略。互斥锁适合任务间资源互斥，二值信号量适合事件通知；中断不能等待锁，只能使用允许在中断中调用的接口，并按移植层要求请求切换。

### 可编译示例：有界队列

下面是独立的标准语言示例，用于验证本节核心计算或状态处理，不依赖特定芯片或外设。环境：普通电脑上的 GCC，支持 C11；不指定芯片。保存为 `example.c`，执行 `gcc -std=c11 -Wall -Wextra -Werror example.c -o example && ./example`。示例参数仅用于演示，移植到实际系统时须按照目标平台补充并发保护、错误处理和硬件接口。

```c
#include <stdio.h>

typedef struct { int a[4]; unsigned head, count; } Queue;
int push(Queue *q, int x) { if (q->count == 4) return 0; q->a[(q->head + q->count) % 4] = x; q->count++; return 1; }
int pop(Queue *q, int *x) { if (!q->count) return 0; *x=q->a[q->head]; q->head=(q->head+1)%4; q->count--; return 1; }

int main(void) {
    Queue q = {0}; int x; push(&q, 42); if (pop(&q, &x)) printf("%d\n", x);
    return 0;
}
```

这个例子刻意保持单线程、有限输入和明确初始状态，便于先核对处理顺序。它不是完整设备驱动或生产级实现：实际项目需结合平台的数据表示、资源限制和故障策略扩展。计算结果应使用已知输入手工核对，再通过边界输入检查溢出、容量耗尽或非法参数。

### 调试方法与常见坑

先检查任务是否创建成功、调度器是否启动以及栈余量，再观察队列深度、运行时间和任务状态。中断优先级的数值方向及允许调用内核接口的范围由处理器移植层和配置共同决定；错误设置可能只在高负载下触发。避免持锁等待不相关事件，并规定多个锁的获取顺序。

### 补充实践要点

周期任务可使用内核提供的相对或绝对节拍延时接口，前者在处理时间变化时容易产生周期漂移，后者有助于保持预定节拍，但任务超期时仍需明确如何处理。栈不足可能破坏相邻内存，启用内核提供的检查并结合高水位测量，但测量结果不能替代最坏调用路径分析。队列发送结构体通常复制数据，发送指针则只复制指针，数据生命周期必须由应用维护。动态内存耗尽时要有可观测的失败处理。

实际验收时，应把上述流程转化为可重复的检查项，记录输入条件、预期行为、测量方法和判定结果。对任何依赖硬件的结论，确认芯片型号、板卡版本及软件配置后再复测；不同条件下出现的差异应单独记录。遇到无法确定的时序或参数，应查阅对应版本的数据手册与参考手册，不应根据相似型号猜测。
