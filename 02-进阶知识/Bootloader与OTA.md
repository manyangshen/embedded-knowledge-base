---
id: "ekb-doc-000016"
title: "Bootloader 与 OTA"
entity_type: "doc"
content_form: "参考"
aliases: ["Bootloader与OTA"]
keywords: ["Bootloader 与 OTA", "进阶知识", "OTA", "Bootloader", "Flash", "GCC"]
domain: ["嵌入式开发"]
lifecycle: ["学习"]
user_tasks: ["查阅Bootloader 与 OTA"]
depth: "实践"
platforms: ["通用"]
versions: [{"component": "目标硬件和软件", "scope": "未知"}]
sources: [{"location": "02-进阶知识/Bootloader与OTA.md", "note": "原文定位；不代表独立验证证据"}]
verification_level: host-compiled
verification: {"status": "待复核", "basis": "适用版本及验证证据尚需复核；本页主机示例的 GCC 编译和运行记录见 docs/stage19-host-verification.md（仅覆盖示例）"}
updated: "2026-12-02"
relations: [{"type": "same_mechanism", "target": "ekb-doc-000176", "evidence": "02-进阶知识/Bootloader与OTA.md#扩展可信启动和可恢复更新 与 02-进阶知识/安全启动链设计.md#原理与信任边界：以签名验证镜像来源与完整性，更新恢复和启动信任链的覆盖范围各自不同。"}]
---
# Bootloader 与 OTA

Bootloader 选择可启动映像；OTA 负责传送更新包。签名验证、兼容性、断电恢复与试运行确认必须贯通，单靠传输校验无法证明固件来源。

## 场景：双槽设备更新后的试运行

**背景**：远程设备可能在下载、启动新版本或写确认标记时断电；不能因为下载结束就丢弃可工作的旧映像。

**方案**：将更新写入非活动槽，验证边界、完整性、签名、硬件兼容性及版本策略，再持久化待试运行状态。启动器从持久状态选择槽位；新固件完成健康检查后确认，否则下一次启动回退旧槽。持久标记采用目标介质支持的断电安全机制；不同 Flash 的擦写和原子性不能假定相同。

**代码**：以下是可运行的纯内存决策模型，不写 Flash、不验证签名，也不实现实际启动。保存为 `ota_model.c`，运行 `cc -std=c11 -Wall -Wextra -Werror ota_model.c -o ota_model && ./ota_model`。

```c
#include <stdio.h>

enum state { STABLE, TRIAL, CONFIRMED };
enum slot { OLD_SLOT, NEW_SLOT };

static enum slot boot(enum state state)
{
    return state == TRIAL || state == CONFIRMED ? NEW_SLOT : OLD_SLOT;
}
static enum state after_reset(enum state state)
{
    return state == TRIAL ? STABLE : state;
}
int main(void)
{
    enum state state = TRIAL; /* 已完成验证并持久化试运行状态 */
    if (boot(state) != NEW_SLOT) return 1;
    state = after_reset(state); /* 未确认时复位 */
    if (boot(state) != OLD_SLOT) return 1;
    state = CONFIRMED; /* 另一次试运行通过健康检查并持久化确认 */
    if (boot(after_reset(state)) != NEW_SLOT) return 1;
    puts("trial rollback and confirmation: ok");
    return 0;
}
```

**验证**：模型应输出 `trial rollback and confirmation: ok`。在目标板逐阶段注入断电，检查下载、验证、标记更新、试运行和确认后的启动槽；还需测试错误签名、截断、越界、错误硬件及版本策略。实际实现必须防止在试运行启动前断电造成无限重试，且确认与回退状态都要能从损坏记录恢复；这些能力不由上面的模型提供。

## 扩展：可信启动和可恢复更新

### 原理细节

更新需要区分传输错误、存储损坏与恶意替换。校验和或循环冗余校验可以检测部分意外错误，但不能证明固件来源；真实性应依靠经过验证的数字签名和安全保存的信任根。版本策略还要考虑回滚攻击、密钥轮换和设备硬件兼容性。

### 时序与实施流程

典型双分区流程是接收并写入非运行分区，检查长度和目标范围，验证完整性及签名，原子地记录待试运行状态，重启进入新版本；新版本完成健康检查后确认，否则恢复旧版本。每个持久状态的写入都要考虑断电，具体原子粒度和擦写规则以存储器手册为准。

### 可编译示例：更新状态转换

环境：支持 C11 的 GCC；保存为 `example.c`，运行 `gcc -std=c11 -Wall -Wextra -Werror example.c -o example && ./example`。

```c
#include <stdio.h>

typedef enum { OLD, DOWNLOADED, VERIFIED, TRIAL, CONFIRMED } State;
State advance(State s, int ok) { if (!ok) return OLD; switch(s) { case OLD:return DOWNLOADED; case DOWNLOADED:return VERIFIED; case VERIFIED:return TRIAL; case TRIAL:return CONFIRMED; default:return CONFIRMED; } }

int main(void) {
    State s=OLD; for(int i=0;i<4;i++) s=advance(s,1); printf("%d\n",(int)s);
    return 0;
}
```

从 OLD 连续四次成功依次到 DOWNLOADED、VERIFIED、TRIAL、CONFIRMED，预期输出 `4`；任一步 `ok=0` 返回 OLD，示例未实现掉电恢复和镜像认证。

### 调试方法与常见坑

对下载、擦除、写入、状态切换和首次启动的不同位置注入断电，检查设备是否仍有可启动映像。验证错误签名、截断文件、越界长度、旧版本和错误硬件型号均被拒绝。跳转应用前还需按架构和芯片要求处理向量表、堆栈、外设及中断状态，不能复制其他型号的固定地址。

### 补充实践要点

固件清单应明确镜像长度、目标硬件、版本和签名覆盖范围，解析时先检查字段边界，再使用长度进行存储操作。不要在验证之前信任镜像提供的地址或入口点。试运行确认必须由足够的健康检查触发，并为反复重启设置有限的尝试次数。安全版本计数器的防回滚能力取决于其不可回退存储机制。示例仅演示内存中的状态迁移，没有实现签名、断电安全存储或实际启动跳转。

实际验收时，应把上述流程转化为可重复的检查项，记录输入条件、预期行为、测量方法和判定结果。对任何依赖硬件的结论，确认芯片型号、板卡版本及软件配置后再复测；不同条件下出现的差异应单独记录。遇到无法确定的时序或参数，应查阅对应版本的数据手册与参考手册，不应根据相似型号猜测。
