# KiCad 检查配置与原理图网格修复的证据边界（2026-12-03）

产品案例起点 `cb0fa49559c4cbe47763a9531380f0e146b33409`：KiCad 10.0.8 PCB DRC 中 missing_courtyard、track_not_centered_on_via、tuning_profile_track_geometries、footprint_filters_mismatch、footprint_type_mismatch 共 5 类原被忽略。隔离副本将五类全部启用为 warning，并用 `--severity-all --refill-zones --schematic-parity --exit-code-violations` 复查：违规 0、未连接 3、一致性 0、忽略类 0，退出 5。把类别启用为警告并纳入检查并不意味着这些类别应在所有项目中定为警告，也不意味着电路或高速性能合格。审查报告必须包括警告、未连接项、忽略项、退出码和输入版本。

J2 符号原点及其直接标签一起沿 x 移动 0.05 mm 后，ERC 离网格警告 1→0；完整网表按网名与节点成员比较，220 网变化 0。比较仅证明连接成员未变化，不证明引脚用途正确。其余 164 项 ERC 错误仍开放，不应批量标 NC 或靠未实现供电的 power flag 消除。PCIe 中心线筛查仍 FAIL，238 走线段；换层过孔增强检查仍未知，不能用 DRC 0 或消除网格警告代替参考面、回流、SI/PI 或制造审查。

复核失败的命令环境也保留：主机测试初次从根目录运行时漏设 PYTHONPATH，6 个测试模块导入失败；设置 `PYTHONPATH=software` 后 18 项通过。这是主机软件测试，不是实板测试。用户项目中保存原始 JSON、日志、网表比较脚本和状态；本记录不更改该项目锁定的知识库基线，也不授权制造或投板。
