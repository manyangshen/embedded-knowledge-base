# I2C 案例二

I2C 在 400 kHz 下偶发读错。波形实测：SCL 上升时间约 620 ns，SDA 上升时间约 580 ns，上拉电阻 4.7 kΩ，总线挂了 4 个器件。日志：addr_nack=5，data_err=96，timeout=2。请判断问题更像哪一类，并给出下一步检查。
