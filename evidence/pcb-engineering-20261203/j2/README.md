# J2 边界删线及 USB 占位探针：未完成，不可制造

锁定上游 `34f0e7f5fbca441191e20ed55d93cf8614e12bed`，KiCad/pcbnew 10.0.8。基线 DRC 6 错误、0 未连接、0 shorting、1 courtyard；错误只计 violations 中的 error，未连接单列。报告和项目规则中的忽略/排除项仍生效。J2、M3、SP8、R103、R107 各 −Y 1 mm，重载坐标分别 (120.591,85.751)、(40.740,85.7795)、(40.750,85.750)、(123.080,73.360)、(119.530,73.350)。未移动电容组或平移走线。

边界为 [114,129] × [71,98] mm。`prepare.py` 找移动封装焊盘的非地网络，对两端都在边界的 481 条线段/圆弧删铜，保留过孔与跨边界线；因此不是解决方案，也不能证明已移除所有受影响障碍。导出 `boundary.dsn` 成功，但未导入 freerouting：已有 OpenJDK 21，下载 GitHub release 时 DNS 失败，未发现本地 jar（`freerouting-attempt.txt`）。DSN 尚未经独立布线器验证。保留移除对象清单、DSN 及 DRC。边界的固定矩形使删线过多，81 余项未连接也不证明路由不可行。

| 阶段 | 错误 | 未连接 | shorting_items | courtyard | 说明 |
| --- | ---: | ---: | ---: | ---: | --- |
| 原板重填 | 6 | 0 | 0 | 1 | 既有基线 |
| 边界删线与移动 | 62 | 83 | 14 | 1 | 原对象重载后 23 个归网变化 |
| PERST 单网四段试线 | 63 | 82 | 15 | 1 | 未连接减少一项但 DRC 增量有冲突；撤回 |
| 从删线候选隔离归网 | 62 | 91 | 15 | 1 | 删除 14 条边界内误归网线段；9 个过孔仍归错网 |
| USB J3 +Y 1 mm，占位 | 21 | 4 | 4 | 1 | 未重布；J12 孔间距及内层电源冲突 |
| USB J3 +X 1 mm，占位 | 42 | 10 | 12 | 1 | 未重布 |
| USB J3 −X 1 mm，占位 | 51 | 10 | 14 | 5 | 未重布 |

`perst-drc.json` 是试线后单独重填 DRC，尝试没有通过；`isolate-drc.json` 从试线前的删线候选独立生成。与原始对象 UUID 对照，`ripup-audit.json`/`perst-audit.json` 各 23 个网络变化；`isolate-audit.json` 仍有 9 个过孔变化，物理短路使简单修改网名无法保证保持。没有在此状态下继续下一网。`isolate.json` 保存删除及未删除 UUID，`*-drc.json` 是原始报告。审计脚本同时输出的 movement mismatch 按**上一轮平移规则**计算，与本轮无关；本轮只使用 original_net_changes。

实际路径采样沿与原板同一组 PCIe0 网络的外层线段及圆弧，以不大于 0.1 mm 的等分中点投影至重填后的相邻 GND：原板 F.Cu→In1.Cu 841/1033、B.Cu→In6.Cu 367/709；隔离候选 841/1033、71/159（`path-sampling.json`）。改后分母因删线显著变化，且仍有错网与断线，不能推断达标或用于 SI 签核。此方法也不覆盖过孔回流、反焊盘、内层路径及铜区的全局连通。

`isolate-failed.kicad_pcb.gz` 为隔离试验板，与同目录 `.kicad_pro`/`.kicad_dru` 配套保存以备重载；并非完成的可交付工程。`work/j2-boundary*` 及 `work/usb-j3-*` 另保留本机试验副本，路径未纳入业务仓库；源克隆未改动。`sha256.txt` 记录原板、失败板及 DSN。此前 PCIe 平移失败证据仍在 `../jetson-j2-topology/`。

复现从项目根目录操作：将锁定上游的 PCB、工程和规则复制到空的 `work/j2-boundary/`，然后执行 `/tmp/AppDir/bin/python3.11 evidence/jetson-j2-boundary/prepare.py`；脚本直接修改该工作副本，切勿在上游或已有试验目录运行。用 `/tmp/AppDir/usr/bin/kicad-cli pcb drc --refill-zones --save-board --format json -o <report.json> <matching-project-board.kicad_pcb>` 复跑。试线脚本期望从删线板复制至 `work/j2-boundary-perst/`，隔离脚本期望从删线板复制至 `work/j2-boundary-netfix/`。填铜及 DRC 应每次单独执行；不要把 DRC 命令退出 0 作为合格。`sample-path.py <filled-board>` 用原板基线重填副本进行实际路径采样。

未达门槛：尚需可用约束布线器，或实现真正逐网避障并在每次 DRC 后清理所有物理短路与误归网；再对 USB 或 PCIe 的完整选址和全部受影响网络重布。随后仍需原理图/PCB 一致性、ERC、3D/机械装配、完整差分长度与回流、板厂叠层/阻抗、SI/PI、制造、链路及实板验证。本轮没有合格工程、业务提交或知识库更新推送；未建立 PR。项目基线检查通过，不代表硬件验收。
