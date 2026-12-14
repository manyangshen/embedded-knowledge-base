# KiCad 10 replay 与变体实测

## 安装记录
- 首次 apt-get install -y kicad 失败：E: Unable to locate package kicad，退出码 100。
- apt-get update 退出码 0；Debian trixie 候选为 KiCad 9.0.2。
- apt 安装 KiCad 9.0.2 成功，pcbnew 版本为 9.0.2；但 replay 在 KiCad 9 下以 AttributeError: NoneType object has no attribute GetTracks 失败，退出码 1。
- 随后下载官方 KiCad 10.0.8 Lite AppImage 并解包；使用 AppImage 的 AppDir/bin/python3.11 导入 pcbnew 成功，版本为 10.0.8。

## replay.py 四组结果（KiCad 10）
命令：PATH=/tmp/kicad10-bin:$PATH python3 ~/pcb-lab-pack/pcb-lab/replay.py；python3 指向 KiCad 10 AppImage 的 python3.11。退出码 0。
- continuous：PASS，DRC=0，REF=0，受检走线投影全部有参考铜，缺铜面积 0 mm²。
- plane-void：FAIL，DRC=0，REF=1，受检走线投影缺铜 1.400 mm²，缺铜范围 x=28.000..32.000 mm。
- off-trace-void：PASS，DRC=0，REF=0，受检走线投影全部有参考铜，缺铜面积 0 mm²。
- disconnected：PASS，DRC=5，REF=0，受检走线投影全部有参考铜，缺铜面积 0 mm²。

## 变体实测
变体文件：evidence/reference-variant/moved-void.kicad_pcb。
命令：PATH=/tmp/kicad10-bin:$PATH python3 ~/pcb-carrier/evidence/reference-variant/check_reference.py ~/pcb-carrier/evidence/reference-variant/moved-void.kicad_pcb --rule ~/pcb-carrier/evidence/reference-variant/rule.json
实际输出：FAIL 受检走线投影缺铜 1.400 mm²，缺铜范围 x=35.000..39.000 mm；退出码 1。
几何推算预期：x=35-39 mm、y=14.825-15.175 mm、面积 1.400 mm²。实测 x 范围与面积一致；检查器输出不报告 y 范围，因此 y 方向不能由该输出独立核对。

## 覆盖边界实测结论
- 检查器能定位移动后的参考铜缺口 x 范围并给出缺铜面积。
- 检查器输出只包含 x 范围和面积，不包含 y 范围；需要完整故障坐标时还需读取板几何或扩展输出。
- replay 的 disconnected 组 REF=0 而 DRC=5，说明该参考面检查不负责发现走线断开；断开需由 DRC/连通性检查发现。
- off-trace-void 组 PASS，说明检查范围限于受检走线投影；投影外缺铜不会触发该检查。
- 证据等级：KiCad 10 主机检查与构造试件；未做实板、制造或信号完整性测量。
