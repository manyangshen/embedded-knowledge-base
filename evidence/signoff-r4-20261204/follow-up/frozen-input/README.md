# 第四轮冻结设计证据

产品输入 `1788fa5`。以原第四轮候选（118 个 ERC、1,852 个未覆盖点）为比较基线，从 `follow-up/candidate.patch` 的中间候选（90 个 ERC、605 个未覆盖点）继续。输入工程通过 `git archive` 从产品固定提交提取，用 `git apply` 建立中间候选。检查引用的 PCIe 网络端点都包含在此处导出的 XML 中。

- `01-terminations/` 为厂商检查表决定的专用引脚及 GPIO 端接复跑。ALERT# 的 M.2 条文核对和标记在最终阶段合入。
- `02-tuning/` 为第一轮实布，调到公差内但使用了无同名项目侧文件的 PCB 输入，保存覆盖了工程规则。此外有两处 J2 定位孔避让，均在下一轮纠正。
- `03-tuning-corrected/` 为使用同名项目、保留原规则并补充孔避让后的走线结果。Shapely 2.2.0 用于保守铜间距预检，实际检查使用 KiCad DRC。
- `04-reference/` 为未采用的附加铺铜试验。In7.Cu 在该八层板上未启用。仅用 In4.Cu、In5.Cu 的临时试件报告缺少本地库且未观察到覆盖数改善。
- `05-final/` 为落仓前，`06-committed/` 为从本地产品提交归档重建。复测时启用全严重度 ERC、DRC，PCB 重填、保存、报告所有走线错误和原理图一致性。参考面筛查使用产品固定提交中原脚本。
- `product.patch.gz` 是完整产品补丁。在产品基线使用 `gzip -dc product.patch.gz | git apply --check -` 校验，随后可按同样方式应用。不含本地用户设置或自动生成的制造输出。
- `product-input-1788fa5/` 是链接复核所用的原产品文件快照，链接来自两份第三轮记录，快照文件保留其上下文。
- 与硬件连接、可制造性和验收相关的状态见[决策记录](../../../../docs/design-decisions-r4-2026-12-04.md)及[签核](../../../../docs/quality-upgrade-round4-signoff-2026-12-04.md)。
