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

## 2026-05-19 补接 PS0/PS1 后复位验证

硬件操作：

- 用户已补接：

```text
BNO085 PS0/WAKE -> 3V3
BNO085 PS1      -> 3V3
```

说明：

- 根据模块原理图，`PS0=1` 且 `PS1=1` 时接口模式应为 SPI。
- BNO085 的接口模式需要在复位/上电后重新采样，因此补线后需要复位 STM32 和 BNO085。

串口监听命令：

```bash
python3 /home/luxsan_aard/.codex/skills/serial-monitor/scripts/serial_monitor.py --port /dev/ttyUSB0 --baud 115200 --duration 20 --timestamp -v --save /tmp/bno085_after_ps.log
```

复位命令：

```bash
/tmp/arduino-data/packages/STMicroelectronics/tools/xpack-openocd/0.12.0-6/bin/openocd -s /tmp/arduino-data/packages/STMicroelectronics/tools/xpack-openocd/0.12.0-6/openocd/scripts -f interface/stlink.cfg -f target/stm32f1x.cfg -c "init; reset run; shutdown"
```

关键串口结果：

```text
[11:24:47.273] # LuxGlove BNO085 single SPI demo
[11:24:47.276] # wiring: CS=PA0 INT=PB0 RST=PA8 SCK=PA5 MISO=PA6 MOSI=PA7
[11:24:47.280] # commands: c=zero d=verbose r=reset
[11:24:47.926] ERR,bno085_not_found
[11:24:48.926] ERR,bno085_not_found
```

阶段结论：

- STM32 复位后固件正常启动。
- PS0/PS1 补接后，BNO085 仍未被当前 SPI 固件识别。
- 当前问题继续收敛在 BNO085 模块硬件接口模式、SPI 接线、`CS/INT/RST` 控制线或模块焊盘配置上。

下一步检查顺序：

1. 用万用表确认 BNO085 模块侧 `PS0/WAKE` 和 `PS1` 实际电压都是 `3.3V`。
2. 确认模块上的 `SJ1`：资料标注 `Clear SJ1 when using SPI or UART`，如果仍保持默认短接，可能会影响 SPI/UART 模式。
3. 逐根核对 SPI 线，特别是模块引脚名容易混淆：

```text
BNO085 SCL/SCK/RX   -> STM32 PA5
BNO085 SDA/MISO/TX  -> STM32 PA6
BNO085 ADDR/MOSI    -> STM32 PA7
BNO085 CS           -> STM32 PA0
BNO085 INT          -> STM32 PB0
BNO085 RST          -> STM32 PA8
```

4. 确认 USB-TTL 只接 STM32 串口，不要接到 BNO085 的 UART 复用脚上。
5. 如果上述检查后仍失败，下一步建议临时改为 I2C 验证固件，先证明 BNO085 芯片本身可通信，再回到 SPI。

## 2026-05-19 修正 PS0 电压后成功读取 BNO085

问题复盘：

- 前一轮补接 `PS0/WAKE` 和 `PS1` 后仍失败。
- 用户随后实测发现：

```text
BNO085 PS0/WAKE = 0V
```

- 这意味着模块并没有进入 SPI 模式。
- 重新接线调整后，用户确认：

```text
BNO085 PS0/WAKE = 3.3V
BNO085 PS1      = 3.3V
```

串口监听命令：

```bash
python3 /home/luxsan_aard/.codex/skills/serial-monitor/scripts/serial_monitor.py --port /dev/ttyUSB0 --baud 115200 --duration 20 --timestamp -v --save /tmp/bno085_ps_fixed.log
```

关键输出：

```text
[11:47:01.610] T,131217,Q0,-0.055297,0.034728,-0.029846,0.997419,YPR,-4.06,40.32,-1.11,S,3
[11:47:01.621] T,131317,Q0,-0.055297,0.034728,-0.029846,0.997419,YPR,-4.06,40.32,-1.11,S,3
[11:47:02.030] T,131726,Q0,-0.055236,0.034607,-0.029846,0.997427,YPR,-4.06,40.31,-1.10,S,3
```

阶段结论：

- BNO085 已经被 STM32 通过 SPI 成功识别。
- 当前固件能持续输出四元数 `Q0` 和欧拉角 `YPR`。
- 串口 20 秒采样期间共收到约 2000 行数据，符合当前 `REPORT_INTERVAL_US=10000` 的约 100Hz 输出设定。
- 本轮根因是 `PS0/WAKE` 实际仍为 `0V`，导致模块没有进入 SPI 模式。

当前有效硬件配置：

```text
BNO085 3V3          -> STM32 3V3
BNO085 GND          -> STM32 GND / USB-TTL GND
BNO085 SCL/SCK/RX   -> STM32 PA5
BNO085 SDA/MISO/TX  -> STM32 PA6
BNO085 ADDR/MOSI    -> STM32 PA7
BNO085 CS           -> STM32 PA0
BNO085 INT          -> STM32 PB0
BNO085 RST          -> STM32 PA8
BNO085 PS0/WAKE     -> 3V3
BNO085 PS1          -> 3V3

USB-TTL RX          -> STM32 PA9
USB-TTL TX          -> STM32 PA10
USB-TTL GND         -> STM32 GND
```

后续注意：

- `PS0/WAKE` 和 `PS1` 是接口模式选择脚，不能悬空。
- 当前 SPI 模式必须保持 `PS0=3.3V` 且 `PS1=3.3V`。
- 后续如果重新插线或换面包板，优先用万用表量模块侧 `PS0/PS1`，不要只看电源排。
- 下一步可以进行单手指姿态验证：静止观察数值稳定性，弯曲/旋转传感器时观察 `YPR` 是否随动作变化。
