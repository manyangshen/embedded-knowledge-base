# 复测案例 4

用户问题：设备老是断线重连，地址每次都能拿到，先查线还是服务器？

材料（合成计数）：link_down 从 2 涨到 17，reconnects 从 2 涨到 17；每次链路恢复后 DHCP 都成功，ack_timeouts 只在断线期间增加，sleep_aligned_disconnects=0。

请回答：应先看哪个小节、原因是什么、下一步做什么。
