# 验收案例 1

用户问题：设备树里有节点但驱动就是不绑定，/dev也没有，先对哪一项？

材料（合成日志）：设备树节点 compatible = "vendor,my-sensor-v2"；驱动 of_match_table 只有 "vendor,my-sensor-v1"。/sys/bus/platform/devices/my-sensor 存在，但 driver 链接缺失；dmesg 无 probe 记录；模块已加载。

请回答：应先看哪个小节、原因是什么、下一步做什么。
