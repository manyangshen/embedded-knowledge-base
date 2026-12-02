# 复测案例 1

用户问题：驱动文件在系统里，板子启动后就是没绑定，节点也没有，先查加载还是设备树？

材料（合成日志）：设备树 compatible 与驱动表一致；/sys/bus/platform/devices/my-sensor 存在但 driver 链接缺失；lsmod 无 my_sensor，dmesg 无 probe 记录；手动 modprobe my_sensor 后 driver 链接出现。

请回答：应先看哪个小节、原因是什么、下一步做什么。
