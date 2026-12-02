# 全局变量案例一

固件复位后全局变量初值不对：int g_count = 42; 读到的却是 0。map 文件摘录：.data 段 VMA=0x20000000，LMA=0x08004000，_sidata=0x08004000，_sdata=0x20000000，_edata=0x20000120。启动代码里 Reset_Handler 直接调用 main。请说明原因与下一步检查。
