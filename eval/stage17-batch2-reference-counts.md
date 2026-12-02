# 阶段17批次2：高频引用文档统计

统计时点为本批次评测运行前。遍历仓库 Markdown，排除 eval 下名称以 holdout 开头的文件与目录以及隐藏工具目录；统计指向已登记 Markdown 文档的仓库内相对 Markdown 链接及正文中的显式文档 ID，每次出现各计一次，排除自引用。锚点归并到文档；按次数降序，同次数按路径字典序，截取 40 篇。链接和 ID 若同时出现则各算一次。评测后生成的报告不回溯改变本次选集。

| 排名 | 文档路径 | 总引用 | 链接 | ID |
| ---: | --- | ---: | ---: | ---: |
| 1 | `02-进阶知识/通信协议.md` | 115 | 113 | 2 |
| 2 | `05-问题速查/HardFault.md` | 97 | 80 | 17 |
| 3 | `03-企业级项目全流程/系统调试.md` | 93 | 91 | 2 |
| 4 | `01-基础知识/C语言进阶要点.md` | 87 | 71 | 16 |
| 5 | `04-面试题库/项目深挖.md` | 76 | 69 | 7 |
| 6 | `docs/diagnosis/serial-byte-loss.md` | 64 | 16 | 48 |
| 7 | `02-进阶知识/中断与DMA详解.md` | 58 | 24 | 34 |
| 8 | `05-问题速查/I2C无应答.md` | 56 | 12 | 44 |
| 9 | `05-问题速查/DMA传输错误.md` | 54 | 11 | 43 |
| 10 | `docs/deep/i2c-spi-uart-timing.md` | 52 | 20 | 32 |
| 11 | `docs/diagnosis/stale-data-after-optimization.md` | 51 | 8 | 43 |
| 12 | `docs/diagnosis/i2c-nack-bus-hang.md` | 45 | 17 | 28 |
| 13 | `02-进阶知识/FreeRTOS.md` | 40 | 26 | 14 |
| 14 | `01-基础知识/编译链接与启动流程.md` | 39 | 16 | 23 |
| 15 | `docs/problems/rtos-priority-inversion.md` | 39 | 9 | 30 |
| 16 | `02-进阶知识/链接脚本与内存布局.md` | 36 | 20 | 16 |
| 17 | `05-问题速查/故障排查模板.md` | 35 | 32 | 3 |
| 18 | `docs/deep/boot-process-and-linker-script.md` | 34 | 14 | 20 |
| 19 | `docs/problems/dma-cache-stale-data.md` | 34 | 6 | 28 |
| 20 | `docs/problems/linux-driver-no-dev-node.md` | 34 | 6 | 28 |
| 21 | `docs/deep/interrupt-and-dma.md` | 33 | 11 | 22 |
| 22 | `03-企业级项目全流程/开源案例拆解.md` | 32 | 23 | 9 |
| 23 | `05-问题速查/OTA升级变砖.md` | 31 | 7 | 24 |
| 24 | `03-企业级项目全流程/固件版本管理与发布流程.md` | 29 | 10 | 19 |
| 25 | `04-面试题库/硬件基础.md` | 28 | 9 | 19 |
| 26 | `docs/problems/network-disconnect-send-fail.md` | 28 | 6 | 22 |
| 27 | `01-基础知识/数字电路.md` | 27 | 11 | 16 |
| 28 | `02-进阶知识/FOC电机控制入门.md` | 27 | 6 | 21 |
| 29 | `02-进阶知识/传感器融合.md` | 26 | 7 | 19 |
| 30 | `05-问题速查/Flash写入失败.md` | 25 | 8 | 17 |
| 31 | `05-问题速查/功耗异常.md` | 25 | 8 | 17 |
| 32 | `docs/diagnosis/hardfault-intermittent.md` | 25 | 11 | 14 |
| 33 | `docs/problems/battery-standby-current.md` | 25 | 7 | 18 |
| 34 | `docs/problems/i2c-speedup-read-errors.md` | 25 | 4 | 21 |
| 35 | `docs/problems/uart-layer-loss.md` | 25 | 3 | 22 |
| 36 | `00-宝宝教学/点亮第一个LED.md` | 24 | 21 | 3 |
| 37 | `01-基础知识/模拟电路.md` | 24 | 9 | 15 |
| 38 | `01-基础知识/采样定理与混叠的工程应用.md` | 24 | 8 | 16 |
| 39 | `04-面试题库/C语言.md` | 24 | 10 | 14 |
| 40 | `02-进阶知识/可靠性与EMC.md` | 23 | 9 | 14 |

仅填空的 aliases 和有证据支持的 relations；已有字段保持不变。知识模型没有通用“相关阅读”关系，普通导航链接不强行记为必要前置；正文明确声明关系为空的页面也保持一致。
