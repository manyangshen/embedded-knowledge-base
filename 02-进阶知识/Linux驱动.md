---
id: "ekb-doc-000021"
title: "Linux 驱动"
entity_type: "doc"
content_form: "参考"
aliases: ["Linux驱动"]
keywords: ["Linux 驱动", "进阶知识", "驱动", "I2C", "Linux", "中断"]
domain: ["嵌入式开发"]
lifecycle: ["学习"]
user_tasks: ["查阅Linux 驱动"]
depth: "实践"
platforms: ["嵌入式 Linux"]
versions: [{"component": "目标硬件和软件", "scope": "未知"}]
sources: [{"location": "02-进阶知识/Linux驱动.md", "note": "原文定位；不代表独立验证证据"}]
verification_level: host-compiled
verification: {"status": "待复核", "basis": "适用版本及验证证据尚需复核；本页主机示例的 GCC 编译和运行记录见 docs/stage19-host-verification.md（仅覆盖示例）"}
updated: "2026-12-02"
relations: [{"type": "same_mechanism", "target": "ekb-doc-000149", "evidence": "02-进阶知识/Linux驱动.md#扩展设备模型与并发 与 02-进阶知识/嵌入式Linux驱动模型入门.md#原理与边界：设备、总线和驱动匹配后进入 probe；接口与资源生命周期依内核版本。"}]
---
# Linux 驱动

Linux 驱动把总线、设备生命周期和用户接口分开处理。设备树或总线枚举描述硬件，匹配成功后 probe 申请资源并初始化；设备移除、失败退出和并发访问都需要清理与同步。

## 场景：I2C 传感器读取身份寄存器

**背景**：传感器 probe 失败，需要分辨总线错误和接错型号；寄存器号、期望值及总线能力取决于具体器件。

**方案**：在 probe 时确认适配器支持所需 SMBus 操作，再读数据手册规定的身份寄存器；负返回值原样传播，读到不匹配值时拒绝绑定。下例仅展示一个辅助函数，不注册驱动，也不假定任何器件参数。API 参见 [Linux I2C 接口文档](https://docs.kernel.org/i2c/smbus-protocol.html)。

**代码**：与已有驱动一起编译；`reg` 和 `expected` 由该型号驱动提供。只有设备明确支持 SMBus byte data 协议时才使用此接口，否则按芯片时序使用正确的 I2C 传输。

```c
#include <linux/errno.h>
#include <linux/i2c.h>
#include <linux/types.h>

static int sensor_check_id(struct i2c_client *client, u8 reg, u8 expected)
{
    s32 id;
    if (!i2c_check_functionality(client->adapter,
                                 I2C_FUNC_SMBUS_READ_BYTE_DATA))
        return -EOPNOTSUPP;
    id = i2c_smbus_read_byte_data(client, reg);
    if (id < 0)
        return id;
    return id == expected ? 0 : -ENODEV;
}
```

**验证**：记录内核版本、设备树、供电、地址与器件手册；已知正确设备应通过，错误期望值应返回 `-ENODEV`，断开设备应返回总线错误。查看内核日志并用逻辑分析仪核对实际传输；不要在内核驱动占用设备时并发使用用户态工具访问。

## 扩展：设备模型与并发

### 原理细节

设备、驱动和总线通过匹配规则关联，匹配后调用探测函数，成功后设备才能正常提供服务。设备树描述硬件连接和资源，但不能替代驱动中的错误处理；地址、时钟、复位、中断和引脚配置都应来自实际硬件描述及绑定文档。卸载或设备移除时要按生命周期释放资源。

### 时序与实施流程

典型流程是匹配设备、申请寄存器和中断、初始化同步对象、注册到合适的内核子系统，然后响应用户空间请求或硬件事件。失败路径必须撤销已经完成的步骤。中断上半部只做必要工作，较长的处理放在线程化中断或工作队列，具体选择取决于上下文和延迟要求。

### 可编译示例：环形缓冲

环境：支持 C11 的 GCC；保存为 `example.c`，运行 `gcc -std=c11 -Wall -Wextra -Werror example.c -o example && ./example`。

```c
#include <stdio.h>

typedef struct { unsigned char a[8]; unsigned head, count; } Ring;
int put(Ring *r, unsigned char x) { if (r->count == 8) return 0; r->a[(r->head+r->count)%8]=x; r->count++; return 1; }
int get(Ring *r, unsigned char *x) { if (!r->count) return 0; *x=r->a[r->head]; r->head=(r->head+1)%8; r->count--; return 1; }

int main(void) {
    Ring r={0}; unsigned char x; put(&r, 42); if (get(&r, &x)) printf("%u\n", (unsigned)x);
    return 0;
}
```

空环形缓冲放入 42 再取出，预期输出 `42`；容量为 8，满时 put 返回 0，空时 get 返回 0。该单线程模型不实现内核并发同步。

### 调试方法与常见坑

检查内核日志和设备树匹配结果，再确认资源申请、中断计数及接口权限。并发访问需要区分可睡眠上下文和原子上下文：互斥锁允许睡眠，自旋锁持有期间不能睡眠。用户指针不能直接当内核指针解引用，复制数据时必须检查返回值。接口和构建方法应以目标内核版本为准。

### 补充实践要点

内核模块与目标内核的配置及构建产物必须匹配，内核内部接口并不承诺跨版本稳定。面向真实硬件时优先接入已有的标准子系统，使电源管理、用户接口和设备生命周期遵守该子系统约定。设备可能在操作进行中被移除，因此要防止工作队列、定时器或中断在资源释放后继续访问对象。用户空间传入的长度、偏移和命令都应验证，避免整数溢出与越界访问。下面的环形缓冲只说明数据结构，不能直接作为并发安全的内核驱动。

实际验收时，应把上述流程转化为可重复的检查项，记录输入条件、预期行为、测量方法和判定结果。对任何依赖硬件的结论，确认芯片型号、板卡版本及软件配置后再复测；不同条件下出现的差异应单独记录。遇到无法确定的时序或参数，应查阅对应版本的数据手册与参考手册，不应根据相似型号猜测。
