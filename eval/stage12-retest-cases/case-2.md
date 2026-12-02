# 复测案例 2

用户问题：日志说驱动已经probe成功了，为什么/dev里还是找不到设备？

材料（合成日志）：dmesg 显示 my-sensor probe 成功；/sys/bus/platform/devices/my-sensor/driver 链接存在；/dev 下无节点，mount 显示 devtmpfs 未挂载，udev 未运行。

请回答：应先看哪个小节、原因是什么、下一步做什么。
