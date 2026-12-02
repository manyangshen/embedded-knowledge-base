# 验收案例 4

用户问题：设备一睡醒就断连重连，醒着时发送正常，先查哪一层？

材料（合成计数）：link_down=0，dhcp_failures=0，ack_timeouts=1，send_queue_full=0；sleep_aligned_disconnects 从 1 涨到 9，断连时刻与休眠唤醒时刻对齐，唤醒后需重新连接。

请回答：应先看哪个小节、原因是什么、下一步做什么。
