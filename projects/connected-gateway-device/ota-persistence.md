# OTA 配置迁移与回滚主机模拟

用途：在发布决策前，检查镜像回滚与配置格式迁移能否共同保留非默认校准值。运行 `python3 projects/connected-gateway-device/ota_persistence.py` 或在项目目录 `make test`。输入是脚本内的校准值 1375（默认 1000）及四个固定注入点；输出是重启后镜像、从哪个持久文件读取及数值。每个阶段都由新进程运行，临时目录中的字节是跨进程唯一状态；每次启动重新读取并验证长度、格式版本和 CRC。测试还读取文件核对、验证半写不能确认和损坏不能加载。

旧镜像的数据 `config-v1.bin` 保留不动；新镜像读取它并另写版本 2 的 `config-v2.bin`。未确认时重启选择旧镜像及 v1；只有 v2 校验通过才确认，确认后重启选择新镜像及 v2。写入中断模拟只写 v2 前 5 字节；完成但未确认时完整 v2 已存在但回滚仍读 v1。四个时点的实际输出：

```text
before: image=old calibration=1375 source=config-v1.bin
during: image=old calibration=1375 source=config-v1.bin
complete: image=old calibration=1375 source=config-v1.bin
confirmed: image=new calibration=1375 source=config-v2.bin
fault injection: image=new calibration=1000 source=BUG: silent factory default; value oracle: FAIL detected
```

故障注入让新镜像仍报告启动成功却返回默认值 1000；自动测试先检查启动成功，再证明期望 1375 的值断言失败，因此仅检查是否启动会漏掉它。

证据等级：主机文件字节与进程重启仿真，未实板。此模型只覆盖列出的检查点，假设配置写入和单字节确认在所选检查点已持久化；不模拟确认写入自身被撕裂、Flash 擦除/写入约束、目录持久化、真实 bootloader、镜像签名或实际掉电。旧版配置在确认后仍保留，生产环境还需定义之后的配置修改、回退和垃圾回收策略；CRC 只检错不认证。实际发布仍须在目标存储和 bootloader 上逐写入点断电、验证元数据原子性、镜像认证、数据读回以及旧新版兼容性。它与 [gateway.c](src/gateway.c) 中仅内存状态机是两个独立抽象，未声称已集成或证明目标实现。

## 原理、来源与回归

[OTA 掉电一致性原理](../../docs/deep/ota-power-loss-consistency.md#原理深入)解释确认点和恢复状态；[MCUboot 上游来源](../../sources/D14.md#mcuboot-文档)用于核对实际 bootloader 版本和升级方式，不代表此模拟已集成 MCUboot。[持久化自动测试](tests/test_ota_persistence.py)检查四个注入点和静默恢复默认值的反例；[验收入口](../../eval/README.md#案例工具与验收的关联)说明这些检查和其他题集的关系；[发布工作流](../../workflows/firmware-release.md#步骤依赖阶段产物与质量检查)要求把目标设备掉电及数据读回纳入验收。
