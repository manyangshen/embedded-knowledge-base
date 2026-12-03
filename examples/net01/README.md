# NET-01 主机复现实验材料

[案例正文](../../docs/problems/net01-offline-recovery.md)说明条件、命令和判据。`before/` 来自业务项目提交 `acc501d`，`after/` 为 `866810a` 后的实现；`tests/net01_acceptance.c` 由业务项目在修复前编写，`receiver/` 及另外两个测试来自 `421a925`。原始输出保存在 `evidence/`，其中修复前失败是预期对照。文件随案例复制，以便不依赖原业务仓库复验；均为主机实验，不含实板或无线验证。
