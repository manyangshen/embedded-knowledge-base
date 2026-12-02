---
id: ekb-doc-000191
title: 全局变量在 main() 前如何初始化
entity_type: doc
content_form: 解释
aliases: ["main 前全局变量初始化", "全局变量启动初始化"]
keywords: ["全局变量", "初始化", "main", "复位", "启动代码", "链接脚本", "Flash", "RAM", "data", "bss", "拷贝", "清零", "C++", "构造函数"]
domain: ["嵌入式开发"]
lifecycle: ["学习", "开发", "调试"]
user_tasks: ["检查复位到 main 的静态存储初始化及 C++ 启动边界"]
depth: 实践
platforms: ["C 静态存储期对象及 C++ 静态对象；裸机 Cortex-M 启动示例"]
versions:
  - component: "主机 GCC"
    scope: "Debian 14.2.0-19，版本 14.2.0；目标工具链未知"
sources:
  - location: "docs/problems/global-init-demo.c"
    note: "正文记录 GCC 主机编译与运行；不是目标板启动证据"
verification_level: host-compiled
verification:
  status: 待复核
  basis: "主机演示与段证据记录 GCC 编译运行、map 和符号；目标启动未实测"
updated: "2026-12-03"
relations:
  - type: prerequisite
    target: ekb-doc-000184
    evidence: "原理深入及 GNU ld 脚本片段；理解运行地址和加载地址"
---

# 全局变量在 main() 前如何初始化

适用范围：C 静态存储期对象，以及 C++ 静态对象的启动边界。先阅读[启动过程与链接脚本：原理深入](../deep/boot-process-and-linker-script.md#原理深入)和其中的 [GNU ld 脚本片段](../deep/boot-process-and-linker-script.md#gnu-ld-脚本片段理解地址而非直接烧录)；运行地址、加载地址和启动代码必须作为一组核对。

## 段与位置

| 常见输出节 | 内容与目标平台常见位置 | 启动动作 |
| --- | --- | --- |
| `.data` | 有非零初值的可写静态存储期对象，例如 `int x = 42`；运行地址 VMA 通常在 RAM，初值的加载地址 LMA 通常在 Flash。 | 复制 Flash 初值到 RAM。 |
| `.bss` | 零初始化的可写静态存储期对象，例如 `int y;`；运行在 RAM，镜像通常不保存整段零字节。 | 清零指定 RAM 范围。 |
| `.rodata` | 只读常量，例如常见的文件作用域 `const int`；通常在 Flash 直接读取，可能被链接脚本并入 `.text`。 | 一般无需复制；若工程安排到 RAM，须按其脚本和启动代码初始化。 |

这是常见布局而非语言规定：零初值对象可能进 `.bss`，优化、工具链、链接脚本、存储介质和地址空间都可能改变节名、位置或是否保留符号。函数内 `static` 同样有静态存储期，不在栈上；其 C 常量初值通常归入 `.data` 或 `.bss`。

## 复位到 main

典型裸机 Cortex-M 复位后先按向量表建立栈和进入 `Reset_Handler`；建立必要的 RAM 硬件条件后，启动代码按**实际链接脚本约定**完成以下动作：

- `_sidata = LOADADDR(.data)` 指向初值源；`_sdata`、`_edata` 是 RAM 目的范围的起点和终点，按半开区间 `[_sdata, _edata)` 从源逐字节复制。
- `_sbss`、`_ebss` 是清零范围的起点和终点，将 `[_sbss, _ebss)` 清零。符号表示地址，不是存放在这些地址的长度；具体名字、对齐和复制单位由工程决定。多个 RAM 段可能有多个复制/清零表；不应覆盖刻意保留的区域。
- 然后按工具链启动约定完成运行库初始化和 C++ 动态初始化，最后进入 `main`。初始化前不能依赖普通全局变量的规定初值。脚本的 `> RAM AT> FLASH`、源镜像和实际烧录地址必须与启动代码一致。

C++ 中，静态初始化（零初始化及可常量初始化部分）先于动态初始化；需要运行代码的命名空间作用域对象构造函数通常由工具链放入 `.init_array`，启动运行库遍历调用。裸机若使用自定义启动文件、未接入标准运行库，必须按该工具链约定手动调用初始化入口（例如某些 GNU 工程的 `__libc_init_array`），并在链接脚本中保留相关数组；检查是否已由其他入口调用，避免重复构造。具体顺序及其他运行库要求以工具链为准。不同翻译单元间动态初始化通常没有可靠的先后约定，构造函数访问另一单元尚未初始化的对象会出错；消除跨单元构造依赖，或按需使用函数内静态对象并确认运行库支持其初始化守卫。函数内静态对象的动态初始化发生在首次经过声明时，并非一定在 `main` 前；若首次调用发生在 `main` 前则可能更早。

## 主机演示与段证据

[演示源码](global-init-demo.c)含已初始化全局、零初始化全局、`const` 全局和有初值静态局部变量。2026-12-02 在本机运行，编译器为 `gcc (Debian 14.2.0-19) 14.2.0`：

```sh
mkdir -p /tmp/ekb-stage8-b3
gcc -std=c11 -Wall -Wextra -Werror -O0 -fno-pie -no-pie docs/problems/global-init-demo.c -Wl,-Map,/tmp/ekb-stage8-b3/global-init-demo.map -o /tmp/ekb-stage8-b3/global-init-demo
/tmp/ekb-stage8-b3/global-init-demo
```

编译退出码 0；程序输出及退出码：

```text
initialized=42 zero=0 const=17 static_local=3,4
程序退出码=0
```

生成的 map 文件 `/tmp/ekb-stage8-b3/global-init-demo.map` 摘录（省略其他输入节及临时对象文件名；大小为十六进制）：

```text
.rodata         0x0000000000402000       0x44
 .rodata        0x0000000000402008       0x3c  [演示对象文件]
                0x0000000000402008              const_global
.data           0x0000000000404008       0x18
 .data          0x0000000000404018        0x8  [演示对象文件]
                0x0000000000404018              initialized_global
.bss            0x0000000000404020        0x8
 .bss           0x0000000000404024        0x4  [演示对象文件]
                0x0000000000404024              zero_global
```

`nm -S -n /tmp/ekb-stage8-b3/global-init-demo` 摘录，局部符号由 `nm` 补充显示：

```text
0000000000402008 0000000000000004 R const_global
0000000000404018 0000000000000004 D initialized_global
000000000040401c 0000000000000004 d local_counter.0
0000000000404024 0000000000000004 B zero_global
```

`objdump -h /tmp/ekb-stage8-b3/global-init-demo` 摘录，依次为大小、VMA、LMA、文件偏移和对齐：

```text
14 .rodata  00000044  0000000000402000  0000000000402000  00002000  2**3
            CONTENTS, ALLOC, LOAD, READONLY, DATA
23 .data    00000018  0000000000404008  0000000000404008  00003008  2**3
            CONTENTS, ALLOC, LOAD, DATA
24 .bss     00000008  0000000000404020  0000000000404020  00003020  2**2
            ALLOC
```

本例主机 ELF 由操作系统加载器映射文件并提供零填充内存，运行库完成启动及适用的构造调用；没有 MCU 的 Flash 到 RAM 复制循环。段头只是布局证据，主机的 VMA/LMA 和固定地址不能套用于 MCU。典型裸机目标由 `Reset_Handler` 和链接脚本符号配合复制、清零并调用所需构造初始化；本 C 演示也没有证明 C++ 构造函数在目标上执行。

## 分支判据与修复后验证

| 观察 | 先检查什么 |
| --- | --- |
| 已初始化可写全局初值错误 | 比较实际烧录镜像、ELF/map 中 `.data` 初值及 LMA/VMA；在复位入口核对 `_sidata/_sdata/_edata`、复制范围、方向和 RAM 是否可用。 |
| 本应为零的全局不为零 | 核对 `_sbss/_ebss` 与启动清零循环、复位路径及保留区；确认变量确实归属该清零范围。 |
| 常量读取错误 | 核对符号实际地址、镜像及烧录位置、访问前存储器是否可读；检查链接脚本是否把只读数据移到须初始化的区域。 |
| C 正常而 C++ 对象不正常 | 检查 `.init_array` 是否保留、运行库初始化入口是否恰好调用一次；检查构造依赖及跨翻译单元顺序。 |
| 单步正常而冷启动异常 | 检查调试器是否预装载 RAM、复位路径、栈与内存初始化顺序，再从真实复位入口观察。 |

修复后保存对应 ELF、map、镜像、脚本和启动文件版本。在目标板以真实冷启动及项目适用的复位方式，从 `Reset_Handler` 观察复制/清零前后，核对范围边界、源内容、目的内容和保留区；到 `main` 首行检查示例变量和需要动态初始化的对象，并多次复测。比较烧录地址与镜像内容，记录编译器、板卡和实际结果；主机成功不能替代这些目标验证。
