# 复测案例 3

用户问题：地址也有、连接也在，但数据发出去总超时，先看队列还是应用？

材料（合成计数）：link_down=0，dhcp_failures=0，tcp_connected 正常；ack_timeouts 从 3 涨到 28，send_queue_full 从 0 涨到 15，application_errors=0。

请回答：应先看哪个小节、原因是什么、下一步做什么。
