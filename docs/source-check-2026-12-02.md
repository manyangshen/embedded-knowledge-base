# 来源 URL 可达性检查 2026-12-02

方法：提取 sources/ 全部 URL 去重后用 curl 检查（HEAD 优先，失败或受限时用 GET 头部复核，超时 15 秒）。失效或无法确认的链接逐条列出，未编造替代链接。

- URL 总数（去重）：64
- 可达：58
- 受限（无法确认内容）：2
- 失效：3
- 网络失败/超时：0
- 其他状态：1

## 失效或无法确认的链接

| URL | 状态码 | 方法 | 类别 |
|---|---|---|---|
| https://csrc.nist.gov/pubs/ir/8259/a/final | 404 | HEAD | 失效 |
| https://developer.arm.com/documentation/100166/0001/Programmers-Model/Processor-memory-model/Private-Peripheral-Bus | 403 | GET | 受限（无法确认内容） |
| https://e2echina.ti.com/cfs-file/__key/communityserver-discussions-components-files/42/0383.A-Single_2D00_Supply-Op_2D00_Amp-Circuit-Collection.pdf | 500 | HEAD | 其他状态 |
| https://www.fda.gov/medical-devices/digital-health-center-excellence/software-medical-device-samd | 404 | HEAD | 失效 |
| https://www.iso.org/publication/PUB200262.html | 403 | GET | 受限（无法确认内容） |
| https://www.st.com/resource/en/datasheet/lsm6ds3.pdf | 404 | HEAD | 失效 |

## 全部结果

| URL | 状态码 | 方法 | 类别 |
|---|---|---|---|
| https://cmake.org/cmake/help/latest/ | 200 | HEAD | 可达 |
| https://community.nxp.com/pwmxy87654/attachments/pwmxy87654/other/18306/1/UM10204_I2CSpec.pdf?inline=true | 200 | HEAD | 可达 |
| https://csrc.nist.gov/pubs/ir/8259/a/final | 404 | HEAD | 失效 |
| https://developer.arm.com/documentation/100166/0001/Programmers-Model/Processor-memory-model/Private-Peripheral-Bus | 403 | GET | 受限（无法确认内容） |
| https://docs.edgeimpulse.com/ | 200 | HEAD | 可达 |
| https://docs.espressif.com/projects/esp-idf/en/stable/ | 200 | HEAD | 可达 |
| https://docs.gitlab.com/ci/ | 200 | HEAD | 可达 |
| https://docs.kernel.org/ | 200 | HEAD | 可达 |
| https://docs.kernel.org/trace/ftrace.html | 200 | HEAD | 可达 |
| https://docs.kernel.org/userspace-api/media/v4l/v4l2.html | 200 | HEAD | 可达 |
| https://docs.kicad.org/ | 200 | HEAD | 可达 |
| https://docs.lvgl.io/ | 200 | HEAD | 可达 |
| https://docs.mcuboot.com/ | 200 | HEAD | 可达 |
| https://docs.oasis-open.org/mqtt/mqtt/v3.1.1/os/mqtt-v3.1.1-os.html | 200 | HEAD | 可达 |
| https://docs.riscv.org/reference/isa/unpriv/unpriv-index.html | 200 | HEAD | 可达 |
| https://docs.u-boot.org/en/latest/ | 200 | HEAD | 可达 |
| https://docs.yoctoproject.org/ | 200 | HEAD | 可达 |
| https://docs.zephyrproject.org/latest/ | 200 | HEAD | 可达 |
| https://docs.zephyrproject.org/latest/develop/test/index.html | 200 | HEAD | 可达 |
| https://docs.zephyrproject.org/latest/develop/twister/index.html | 200 | HEAD | 可达 |
| https://docs.zephyrproject.org/latest/hardware/peripherals/index.html | 200 | HEAD | 可达 |
| https://e2echina.ti.com/cfs-file/__key/communityserver-discussions-components-files/42/0383.A-Single_2D00_Supply-Op_2D00_Amp-Circuit-Collection.pdf | 500 | HEAD | 其他状态 |
| https://gcc.gnu.org/onlinedocs/ | 200 | HEAD | 可达 |
| https://git-scm.com/doc | 200 | HEAD | 可达 |
| https://github.com/ARM-software/CMSIS-DSP | 200 | HEAD | 可达 |
| https://github.com/ARM-software/abi-aa | 200 | HEAD | 可达 |
| https://github.com/FreeRTOS/FreeRTOS-Kernel | 200 | HEAD | 可达 |
| https://github.com/cplusplus/draft | 200 | HEAD | 可达 |
| https://github.com/littlefs-project/littlefs | 200 | HEAD | 可达 |
| https://github.com/llvm/llvm-project/tree/main/libcxx | 200 | HEAD | 可达 |
| https://github.com/tensorflow/tflite-micro | 200 | HEAD | 可达 |
| https://llvm.org/docs/LangRef.html | 200 | HEAD | 可达 |
| https://ocw.mit.edu/courses/6-002-circuits-and-electronics-spring-2007/ | 200 | HEAD | 可达 |
| https://ocw.mit.edu/courses/6-003-signals-and-systems-fall-2011/ | 200 | HEAD | 可达 |
| https://openocd.org/doc/html/ | 200 | HEAD | 可达 |
| https://sourceware.org/binutils/docs/ld/ | 200 | HEAD | 可达 |
| https://sourceware.org/gdb/current/onlinedocs/gdb.html/ | 200 | HEAD | 可达 |
| https://trustedfirmware-m.readthedocs.io/en/latest/ | 200 | HEAD | 可达 |
| https://webstore.iec.ch/en/publication/105222 | 200 | HEAD | 可达 |
| https://webstore.iec.ch/en/publication/22794 | 200 | HEAD | 可达 |
| https://webstore.iec.ch/en/publication/26359 | 200 | HEAD | 可达 |
| https://webstore.iec.ch/en/publication/33615 | 200 | HEAD | 可达 |
| https://webstore.iec.ch/en/publication/5515 | 200 | HEAD | 可达 |
| https://webstore.iec.ch/en/publication/68954 | 200 | HEAD | 可达 |
| https://www.bluetooth.com/specifications/specs/ | 200 | HEAD | 可达 |
| https://www.devicetree.org/specifications/ | 200 | HEAD | 可达 |
| https://www.espressif.com/sites/default/files/documentation/esp32_datasheet_en.pdf | 200 | HEAD | 可达 |
| https://www.fda.gov/medical-devices/digital-health-center-excellence/software-medical-device-samd | 404 | HEAD | 失效 |
| https://www.freertos.org/Documentation/02-Kernel/02-Kernel-features/01-Tasks-and-co-routines/04-Task-scheduling | 200 | HEAD | 可达 |
| https://www.gnu.org/software/c-intro-and-ref/manual/c-intro-and-ref.html | 200 | HEAD | 可达 |
| https://www.iso.org/publication/PUB200262.html | 403 | GET | 受限（无法确认内容） |
| https://www.jenkins.io/doc/book/ | 200 | HEAD | 可达 |
| https://www.open-std.org/jtc1/sc22/wg14/www/docs/n1570.pdf | 200 | HEAD | 可达 |
| https://www.qemu.org/docs/master/system/ | 200 | HEAD | 可达 |
| https://www.st.com/en/microcontrollers-microprocessors/stm32f103/documentation.html | 200 | HEAD | 可达 |
| https://www.st.com/resource/en/application_note/cd00221665.pdf | 200 | HEAD | 可达 |
| https://www.st.com/resource/en/datasheet/lsm6ds3.pdf | 404 | HEAD | 失效 |
| https://www.st.com/resource/en/datasheet/stm32f103c8.pdf | 200 | HEAD | 可达 |
| https://www.ti.com/lit/ds/symlink/lm358b.pdf | 200 | HEAD | 可达 |
| https://www.ti.com/lit/ds/symlink/sn65hvd230.pdf | 200 | HEAD | 可达 |
| https://www.ti.com/lit/pdf/slyt670 | 200 | HEAD | 可达 |
| https://www.ti.com/motor-drivers/overview.html | 200 | HEAD | 可达 |
| https://www.usb.org/documents?search=usb+2.0 | 200 | HEAD | 可达 |
| https://www.winbond.com/resource-files/w25q128jv%20revf%2003272018%20plus.pdf | 200 | HEAD | 可达 |
