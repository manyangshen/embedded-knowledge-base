# 验收案例 2

用户问题：驱动日志说probe推迟了，设备节点一直不出来，下一步等什么？

材料（合成日志）：dmesg 显示 "my-sensor: probe deferred, regulator not ready (-517)" 多次；/sys/bus/platform/devices/my-sensor 存在，driver 链接缺失；compatible 与驱动表一致，模块已加载，依赖的 regulator 驱动尚未 probe。

请回答：应先看哪个小节、原因是什么、下一步做什么。
