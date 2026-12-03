# 联网网关设备

状态：待复核；这是主机协议与升级状态机模拟，[构建记录](build-record.md)不是实际联网、安全升级或掉电一致性的证据。

## 一、需求

将单个主题和二进制载荷封装为 MQTT 3.1.1 QoS 0 PUBLISH，能解析同一受限子集并拒绝截断、长度错误及非法通配符主题。升级写入非当前已确认分区，验证失败或试运行未确认时回退；新版本经自检确认后成为回退基线。实际网关的连接数量、吞吐、存储器和网络环境待确定。

## 二、约束

原有 C 状态机不连接服务器、文件系统或 Flash；状态仅在结构体中模拟持久化，调用 `ota_reboot` 时假设状态完整保留。协议仅接受固定头 `0x30`、剩余长度最多 16383 字节的单包，不处理 TCP 分片粘包。目标预设至少 128 KiB RAM 和 4 MiB Flash；具体型号、分区布局、签名方式与无线协议待确定。

### 资源预算

预算含预计协议和升级设施，不含运行时堆栈及 TLS 实际开销的测量；所有数字待目标验证。

| 项目 | 预算 | 估算依据 |
| --- | --- | --- |
| RAM | 64 KiB / 128 KiB | 网络及 TLS 40 KiB、报文/升级缓冲 16 KiB、状态与裕量 8 KiB；不含栈，依具体库重新计算 |
| Flash | 3 MiB / 4 MiB | 启动与元数据 0.25 MiB、两个固件分区各 1 MiB、证书及预留 0.75 MiB；两个镜像必须各自容纳完整固件 |
| 栈 | 16 KiB，另计入 RAM | 网络任务 8 KiB、升级任务 4 KiB、中断和裕量 4 KiB；与 RAM 项合计 80 KiB |
| 时间 | 10 ms / 单次处理调度片 | 解析及状态转换各预留 2 ms、其余 6 ms 裕量；网络等待及 Flash 擦写另设超时，数值待实测 |

## 三、调研

先读[通信协议](../../02-进阶知识/通信协议.md)理解帧边界，再读[掉电一致性设计](../../02-进阶知识/掉电一致性设计与恢复.md)分析状态持久化。[MQTT 3.1.1 标准](https://docs.oasis-open.org/mqtt/mqtt/v3.1.1/os/mqtt-v3.1.1-os.html)第 2.2.3、3.3 节定义剩余长度和 PUBLISH，本例只实现明确列出的子集。

## 四、选型

候选为自定义帧和 MQTT：选择 MQTT 子集演示标准帧互操作边界，完整产品需选成熟客户端并评估 TLS、QoS 和持久会话。OTA 选择双分区以保留已确认镜像，代价是至少两份应用空间；通过[方案比较 Skill](../../skills/compare-devices-protocols/SKILL.md)在目标选定后量化空间、安全及网络成本。

## 五、架构

业务 → PUBLISH 编码 → 网络发送；接收端需先由传输层积累完整报文，再调用解码器。升级路径为 `IDLE → DOWNLOADING → TRIAL → IDLE`；下载成功且 `verified` 非零后模拟候选镜像试运行，确认后切换已确认分区，下载或试运行中复位则回退。这个抽象将写入验证、启动候选、试运行压缩为一个转换，不等同真实 bootloader。

## 六、接口

`mqtt_publish_encode` 接收以 NUL 结尾的主题、载荷和输出缓冲，返回编码字节数，错误返回 0；主题非空且不得包含 `+`、`#`。`mqtt_publish_decode` 要求输入恰为一个完整帧，成功返回 1，主题及载荷指针借用输入缓冲，长度另行返回，调用方须保持缓冲有效。输出指针只在成功后使用；编解码器不完整校验 UTF-8。`ota_init` 从分区 0 已确认开始；`ota_begin`、`ota_finish`、`ota_confirm` 用 1 表示成功，`ota_reboot` 模拟重启恢复。`verified` 是测试注入结果，**不执行任何摘要或签名检查**。

## 七、实现

1. 在本目录运行 `make`；[gateway.c](src/gateway.c) 和 [gateway.h](src/gateway.h) 包含编解码与 OTA 接口，使用 [GCC 与 Makefile](../../08-工具链与调试/GCC与Makefile.md)核对构建命令。
2. 按[协议边界 Skill](../../skills/review-protocol-boundaries/SKILL.md)检查长度、状态和错误输入；实际联网需单独验证分片重组、主题 UTF-8、TLS 与认证。
3. 按[升级回滚 Skill](../../skills/review-ota-rollback/SKILL.md)列出擦写、元数据提交、启动、自检各阶段的断电路径，实际实现持久化、原子更新与镜像认证。本示例无目标平台专用代码，未进行目标平台编译。

## 八、调试

记录连接及固件版本、主题长度、报文十六进制和状态转换，敏感载荷脱敏；先区分网络未收到、完整帧未拼齐和解析拒绝。OTA 记录活动分区、确认分区、候选分区及验证原因，切勿在现场故障时覆盖原始元数据。依[现场偶发故障工作流](../../workflows/field-intermittent-fault.md)收集证据。

## 九、测试

`make test` 也执行[配置迁移持久化仿真](ota-persistence.md)，由独立进程读取主机文件字节；它独立于 C 状态机，并非真实 Flash。`make test` 执行[测试代码](tests/main.c)：长载荷往返、空载荷、截断、过长编码、无效主题及输出缓冲不足；覆盖重复开始、验证失败、下载中复位、试运行复位、确认与下一轮回滚。预期断言全部通过且退出码 0，结果见[构建记录](build-record.md)。按[测试计划 Skill](../../skills/plan-tests/SKILL.md)扩展 MQTT 互操作、无效 UTF-8、签名、断电注入与故障恢复；真实掉电要求逐个持久化写入点试验并记录硬件/固件/仪器及恢复结果。

## 十、发布

按照[固件发布工作流](../../workflows/firmware-release.md)完成签名密钥管理、目标分区布局、升级与回退、断电恢复和兼容性测试，并归档镜像摘要和签收记录；这些目标证据尚缺，不能据主机结果放行。

## 十一、维护

跟踪网络库和 bootloader 版本、安全更新、分区兼容性及升级成功率；修改协议或升级流程后重跑主机边界和目标断电测试。使用[版本迁移 Skill](../../skills/version-diff-migration/SKILL.md)评估配置差异与迁移风险。

### 已知限制

无 CONNECT、SUBSCRIBE、QoS 1/2、保留消息、完整 UTF-8 校验、流重组、实际 TCP/TLS、鉴权或证书管理；不接受剩余长度三或四字节的有效 MQTT 帧。OTA 无实际 Flash、持久化、镜像签名、反回滚、真实启动或硬件掉电原子性；状态结构体完整保留仅是模拟假设，不可用于产品安全保证。

### 开源引用

参考 [ESP-IDF v5.2.3 OTA 文档](https://docs.espressif.com/projects/esp-idf/en/v5.2.3/esp32/api-reference/system/ota.html) 的双分区、试运行确认和失败回滚设计思想；[ESP-IDF v5.2.3](https://github.com/espressif/esp-idf/tree/v5.2.3) 主项目采用 [Apache-2.0 许可证](https://github.com/espressif/esp-idf/blob/v5.2.3/LICENSE)，第三方组件可能另有许可。本例未复制代码、不使用 ESP-IDF 接口，也不实现其完整启动状态及持久化机制。MQTT 是标准而非开源项目，接口约定来源见调研节。
