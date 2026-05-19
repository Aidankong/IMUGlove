# LuxGlove IMU 调试记录

本文档用于记录 LuxGlove BNO085 / STM32F103C8T6 调试过程，后期可整理成正式操作手册。

记录原则：

- 只记录已经实际执行过的步骤。
- 每一步包含接线、命令、观察结果和注意点。
- 不提前写未验证流程，避免把猜测写成手册。

## 2026-05-19 固件烧录

### 目标

将当前单 BNO085 SPI 读取 demo 烧录到 STM32F103C8T6 Blue Pill，用于后续硬件接线和串口调试。

### 固件

```text
finger_imu_firmware/finger_imu_firmware.ino
```

固件默认引脚：

```text
PA5  SPI1_SCK
PA6  SPI1_MISO
PA7  SPI1_MOSI
PA0  BNO085_CS
PB0  BNO085_INT / HINT
PA8  BNO085_RST
PA9  USART1_TX
PA10 USART1_RX
```

### 探针确认

使用提升权限访问 USB 总线，确认 ST-Link 已连接：

```bash
lsusb
```

关键结果：

```text
Bus 001 Device 051: ID 0483:3748 STMicroelectronics ST-LINK/V2
```

注意点：

- 普通沙箱下 `lsusb` 出现过 `unable to initialize libusb: -99`，需要提升权限访问 USB。
- 已确认电脑能识别 ST-Link/V2。

### 编译命令

```bash
cd /home/luxsan_aard/LuxGlove
arduino-cli --config-file /tmp/arduino-config/arduino-cli.yaml compile \
  --fqbn STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8 \
  finger_imu_firmware/
```

编译结果：

```text
Sketch uses 33352 bytes (50%) of program storage space. Maximum is 65536 bytes.
Global variables use 4364 bytes (21%) of dynamic memory, leaving 16116 bytes for local variables. Maximum is 20480 bytes.
```

### 烧录命令

```bash
cd /home/luxsan_aard/LuxGlove
arduino-cli --config-file /tmp/arduino-config/arduino-cli.yaml upload \
  --fqbn STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8,upload_method=OpenOCDSTLink \
  finger_imu_firmware/
```

烧录结果：

```text
xPack Open On-Chip Debugger 0.12.0+dev-01850-geb6f2745b-dirty
** Programming Started **
** Programming Finished **
** Verify Started **
** Verified OK **
** Resetting Target **
shutdown command invoked
```

结论：

- STM32F103C8T6 固件烧录成功。
- Flash 写入和校验均通过。
- 下一步进入 BNO085 接线和串口读数验证。

## 下一步待记录

后续调试到以下阶段时再追加实际操作记录：

- 单 BNO085 SPI 接线。
- 串口设备识别。
- BNO085 首次读数。
- 零位命令 `c` 验证。
- 调试命令 `d` / `r` 验证。
- 异常现象和处理记录。

## 2026-05-19 单 BNO085 + USB-TTL 初次识别

### 目标

在 1 个 BNO085 和 USB-TTL 已接好的情况下，识别 PC 端串口，并准备读取 STM32 串口输出。

### 用户已完成硬件状态

用户确认：

```text
1 个 BNO085 已接好
USB-TTL 已接好
```

本阶段尚未实际读到串口数据，因此 BNO085 侧接线细节后续读数成功后再补充。

### USB 设备识别

命令：

```bash
lsusb
```

关键结果：

```text
Bus 001 Device 052: ID 1a86:7523 QinHeng Electronics CH340 serial converter
```

结论：

- USB 总线已经识别到 CH340 USB-TTL。
- 说明 USB-TTL 物理接入电脑成功。

### 串口节点检查

命令：

```bash
ls -l /dev/ttyUSB* /dev/ttyACM* 2>/dev/null
python3 -m serial.tools.list_ports -v
```

结果：

```text
no ports found
```

进一步检查驱动：

```bash
lsmod | rg 'ch34|usbserial|cp210|ftdi|cdc_acm'
usb-devices
```

关键结果：

```text
ch341                  24576  0
usbserial              69632  1 ch341

P:  Vendor=1a86 ProdID=7523 Rev=02.64
S:  Product=USB Serial
I:  If#= 0 Alt= 0 #EPs= 3 Cls=ff(vend.) Sub=01 Prot=02 Driver=ch341
```

结论：

- Linux 已加载 `ch341` / `usbserial` 驱动。
- `usb-devices` 显示 CH340 已绑定 `ch341` 驱动。
- 但普通执行环境中没有可用的 `/dev/ttyUSB0`，`pyserial` 也没有发现端口。

### 当前异常现象

普通权限运行串口查看命令：

```bash
timeout 8 python3 tools/bno085_serial_viewer.py /dev/ttyUSB0 --baud 115200
```

结果：

```text
serial.serialutil.SerialException:
[Errno 2] could not open port /dev/ttyUSB0:
[Errno 2] No such file or directory: '/dev/ttyUSB0'
```

注意点：

- 目前还没进入 BNO085 数据读取阶段。
- 当前问题是宿主环境/权限/设备节点层面：USB 能识别 CH340，但普通环境没有暴露可打开的串口节点。
- 下一步需要允许提升权限打开 `/dev/ttyUSB0`，或在宿主终端确认 `/dev/ttyUSB0` 是否存在并可访问。

## 2026-05-19 重新烧录串口心跳调试固件

目的：

- 确认 STM32F103C8T6 固件是否运行。
- 确认 USB-TTL 到 STM32 USART1 的串口链路是否正确。
- 在 BNO085 未识别时持续输出错误，避免只在上电瞬间打印导致漏看。

固件调整：

- BNO085 初始化失败时，每 1 秒输出一次：

```text
ERR,bno085_not_found
```

- 如果 BNO085 初始化成功但暂时没有传感器事件，每 1 秒输出一次：

```text
# waiting_for_bno085_event
```

编译命令：

```bash
arduino-cli --config-file /tmp/arduino-config/arduino-cli.yaml compile --fqbn STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8 finger_imu_firmware/
```

编译结果：

```text
Sketch uses 33436 bytes (51%) of program storage space. Maximum is 65536 bytes.
Global variables use 4372 bytes (21%) of dynamic memory, leaving 16108 bytes for local variables. Maximum is 20480 bytes.
```

烧录命令：

```bash
arduino-cli --config-file /tmp/arduino-config/arduino-cli.yaml upload --fqbn STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8,upload_method=OpenOCDSTLink finger_imu_firmware/
```

烧录结果：

```text
** Programming Started **
** Programming Finished **
** Verify Started **
** Verified OK **
** Resetting Target **
```

串口监听命令：

```bash
timeout 20 python3 -u tools/bno085_serial_viewer.py /dev/ttyUSB0 --baud 115200
```

串口结果：

```text
# opened /dev/ttyUSB0 at 115200
# press Ctrl-C to stop; type c/d/r then Enter to send a command
ERR,bno085_not_found
ERR,bno085_not_found
ERR,bno085_not_found
```

阶段结论：

- USB-TTL 串口链路已经打通。
- STM32 固件已经在运行，并且能通过 `/dev/ttyUSB0` 输出日志。
- 当前故障点从“串口不可读”收敛为“STM32 未通过 SPI 识别 BNO085”。

下一步检查重点：

- BNO085 供电必须为 `3V3`，GND 必须和 STM32、USB-TTL 共地。
- BNO085 与 STM32 的 SPI 线需要逐根确认：`SCK=PA5`、`MISO=PA6`、`MOSI=PA7`、`CS=PA0`、`INT=PB0`、`RST=PA8`。
- 如果模块带 `PS0/PS1` 或协议选择焊盘，需要确认当前配置为 SPI 模式。
- 如果仍持续 `ERR,bno085_not_found`，下一步改固件或硬件连接，先排除协议模式、片选、复位和电平问题。

### 查阅 BNO080/BNO085 模块原理图

资料文件：

```text
IMU/BNO080 BNO085资料/Schematic BNO080.pdf
```

关键内容：

```text
The default is I2C

PS0  PS1  Interface
0    0    I2C
1    0    UART-RVC
0    1    UART
1    1    SPI

Clear SJ1 when using SPI or UART
```

对当前现象的判断：

- 当前固件使用 `begin_SPI()`，但模块默认模式是 I2C。
- 如果模块仍处于默认 I2C 模式，STM32 通过 SPI 初始化必然会失败，并持续输出 `ERR,bno085_not_found`。
- 下一步优先确认模块 `PS0/WAKE` 和 `PS1` 是否都接到 `3V3`，以及 `SJ1` 是否按模块要求断开。
