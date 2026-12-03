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

## 2026-05-19 四个 BNO085 同接后的扫描测试

硬件目标：

- 4 个 BNO085 共用 SPI：

```text
SCK  -> PA5
MISO -> PA6
MOSI -> PA7
RST  -> PA8
3V3 / GND 共用
PS0/WAKE -> 3V3
PS1      -> 3V3
```

- 每个 IMU 独立 `CS` 和 `INT`：

```text
IMU0 CS=PA0 INT=PB0
IMU1 CS=PA1 INT=PB1
IMU2 CS=PA2 INT=PB10
IMU3 CS=PA3 INT=PB11
```

固件备份：

- 已保留单 IMU 可用版本：

```text
firmware_backups/finger_imu_firmware_single_imu_2026-05-19.ino
```

4 路扫描固件说明：

- 当前主固件 `finger_imu_firmware/finger_imu_firmware.ino` 已改为 4 路 SPI 扫描/单路选择调试版。
- 启动时执行 `scanImus()`，逐个尝试初始化 `IMU0` 到 `IMU3`。
- 串口命令：

```text
0/1/2/3 = 激活指定 IMU
c       = 对当前 IMU 设零点
d       = 开关 verbose 输出
r       = 重置当前 IMU
s       = 重新扫描 4 个 IMU
```

重要限制：

- 当前使用的 Adafruit BNO08x Arduino 库内部把 `SPI device`、`INT pin`、`RESET pin` 和 SH2 会话做成全局单例。
- 因此不能简单创建 4 个 `Adafruit_BNO08x` 对象来同时稳定读取 4 路。
- 当前固件先用于确认 4 颗硬件是否都能被 SPI 识别；真正同时输出 4 路姿态需要后续改成多实例 BNO08x 驱动，或重构底层 SH2/SHTP 会话。

编译命令：

```bash
arduino-cli --config-file /tmp/arduino-config/arduino-cli.yaml compile --fqbn STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8 finger_imu_firmware/
```

编译结果：

```text
Sketch uses 34564 bytes (52%) of program storage space. Maximum is 65536 bytes.
Global variables use 4476 bytes (21%) of dynamic memory, leaving 16004 bytes for local variables. Maximum is 20480 bytes.
```

烧录命令：

```bash
arduino-cli --config-file /tmp/arduino-config/arduino-cli.yaml upload --fqbn STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8,upload_method=OpenOCDSTLink finger_imu_firmware/
```

重新扫描命令：

```bash
python3 -c 'import serial,time; ser=serial.Serial("/dev/ttyUSB0",115200,timeout=0.2); ser.reset_input_buffer(); ser.write(b"s"); end=time.time()+14; print("# sent s");
while time.time()<end:
    line=ser.readline().decode("utf-8","replace").strip()
    if not line: continue
    if line.startswith("#") or line.startswith("ERR") or "scan" in line:
        print(line)
ser.close()'
```

扫描结果：

```text
# scan_start
# activate,I,0
ERR,bno085_not_found,I,0
# activate,I,1
ERR,bno085_not_found,I,1
# activate,I,2
ERR,bno085_not_found,I,2
# activate,I,3
ERR,bno085_not_found,I,3
# scan_result,I0=0,I1=0,I2=0,I3=0
ERR,no_imu_online
```

交叉验证：

- 为排除 4 路扫描固件本身的问题，临时烧录单 IMU 备份固件，只测试原先可用的 `PA0/PB0` 这一路。
- 在 4 个 IMU 仍全部接在 SPI 总线上的情况下，单 IMU 固件也输出：

```text
ERR,bno085_not_found
```

阶段结论：

- 新增 3 个 IMU 接上后，原先已验证成功的 IMU0 也无法被识别。
- 这说明当前故障优先怀疑硬件总线/供电/接口模式，而不是 4 路扫描固件本身。

下一步硬件排查顺序：

1. 4 个 IMU 都接着、系统上电时，用万用表量每个模块侧：

```text
3V3 ~= 3.3V
GND 共地
PS0/WAKE = 3.3V
PS1      = 3.3V
CS       空闲时应接近 3.3V
RST      空闲时应接近 3.3V
```

2. 优先检查新接的 3 个 IMU 是否有任意一个未进入 SPI 模式。如果某个模块 `PS0/PS1` 不对，它的 `SDA/MISO/TX` 可能以 UART/I2C 方式占用共享线，导致整条 MISO 总线失效。
3. 若电压都正确，建议保留 4 个模块的 `3V3/GND/PS0/PS1/RST/SCK/MOSI/CS/INT`，先断开 `IMU1-IMU3` 的 `MISO`，只保留 `IMU0 MISO -> PA6`，验证 IMU0 是否恢复。
4. 如果 IMU0 恢复，再逐个接回 `IMU1 MISO`、`IMU2 MISO`、`IMU3 MISO`，找到拉坏 MISO 总线的那一路。
5. 如果只接 IMU0 的 MISO 仍失败，继续断开 IMU1-IMU3 的 `SCK/MOSI/CS/INT`，回到单 IMU 成功接法，再逐个加回模块。

## 2026-05-19 4 个 IMU 改用 USB-TTL 3.3V 供电后复测

硬件操作：

- 用户将 4 个 BNO085 的 `3.3V` 供电线改接到 USB-TTL 的 `3.3V` 输出。
- 目的：排除 STM32 Blue Pill 板载 `3.3V` 输出能力不足的问题。
- 注意：USB-TTL、STM32、4 个 IMU 必须继续共地。

串口扫描命令：

```bash
timeout 20 python3 -u tools/bno085_serial_viewer.py /dev/ttyUSB0 --baud 115200
```

启动后在串口输入：

```text
s
```

关键输出：

```text
# scan_start
# activate,I,0
ERR,bno085_not_found,I,0
# activate,I,1
ERR,bno085_not_found,I,1
# activate,I,2
ERR,bno085_not_found,I,2
# activate,I,3
ERR,bno085_not_found,I,3
# scan_result,I0=0,I1=0,I2=0,I3=0
ERR,no_imu_online
```

阶段结论：

- 改用 USB-TTL `3.3V` 给 4 个 IMU 供电后，扫描结果仍为 `I0=0,I1=0,I2=0,I3=0`。
- 因此当前问题不能仅归因于 Blue Pill 板载 `3.3V` 输出不足。
- 下一步继续优先排查共享 SPI 总线冲突，尤其是 `MISO` 被某个未正确进入 SPI 模式的模块占用或拉低。

下一步操作：

```text
保留 4 个 IMU 的 3V3/GND/PS0/PS1/RST/SCK/MOSI/CS/INT
断开 IMU1、IMU2、IMU3 的 MISO
只保留 IMU0 MISO -> STM32 PA6
然后重新发送 s 扫描
```

预期判断：

- 如果 IMU0 恢复为 `I0=1`，说明 IMU1-IMU3 中至少有一路 MISO 正在破坏总线。
- 如果 IMU0 仍为 `I0=0`，继续把 IMU1-IMU3 的 `SCK/MOSI/CS/INT` 也断开，回到单 IMU 成功接法，再逐步接回。

## 2026-05-19 拔掉 ST-Link 后复测

硬件操作：

- 用户拔掉 ST-Link。
- 4 个 IMU 仍由 USB-TTL 的 `3.3V` 供电。

串口命令：

```bash
timeout 20 python3 -u tools/bno085_serial_viewer.py /dev/ttyUSB0 --baud 115200
```

启动后在串口输入：

```text
s
```

观察到的串口现象：

```text
# LuxGlove BNO085 four SPI scanner
# wiring shared: RST=PA8 SCK=PA5 MISO=PA6 MOSI=PA7 PS0=3V3 PS1=3V3
# LuxGlove BNO085 four SPI scanner
# wiring shared: RST=PA8 SCK=PA5 ...
```

同时夹杂部分乱码/残缺行：

```text
# skip: ...
```

阶段结论：

- 拔掉 ST-Link 后，没有得到稳定的 `# scan_result,...`。
- 串口持续重复出现启动横幅，说明 STM32 很可能在反复复位，或串口/供电参考不稳定。
- 这不是正常的 BNO085 初始化失败现象；正常失败应输出：

```text
# scan_result,I0=0,I1=0,I2=0,I3=0
ERR,no_imu_online
```

下一步判断：

- ST-Link 可能之前参与了稳定供电或稳定共地。
- 拔掉 ST-Link 后，需要确认 STM32 本身仍有可靠供电，且 USB-TTL、STM32、4 个 IMU 必须共地。
- 如果 USB-TTL 的 `3.3V` 同时给 4 个 IMU 供电，电流能力可能不足，导致电压跌落、STM32 复位或串口乱码。

建议下一步：

1. 先把 ST-Link 插回，确认系统恢复到可扫描状态。
2. 用万用表量 STM32 的 `3V3` 和每个 IMU 模块侧 `3V3`，观察是否接近 `3.3V`。
3. 如果要继续不用 ST-Link，建议使用独立 `3.3V` 稳压模块给 4 个 IMU 供电，USB-TTL 只负责串口通信。
4. 保证所有电源的 `GND` 共地。

## 2026-05-19 断开 IMU0 与其余 3 个 IMU 的共享线后复测

硬件操作：

- 用户断开了 `IMU0` 和后面 3 个 IMU 之间的共享连接：

```text
3V3
GND
SCK
MISO
MOSI
RST
```

目的：

- 隔离后面 3 个 IMU 对共享 SPI 总线的影响。
- 验证 IMU0 是否能恢复到之前单 IMU 成功读取的状态。

串口命令：

```bash
timeout 20 python3 -u tools/bno085_serial_viewer.py /dev/ttyUSB0 --baud 115200
```

启动后输入：

```text
s
```

关键输出：

```text
# scan_start
# activate,I,0
ERR,bno085_not_found,I,0
# activate,I,1
ERR,bno085_not_found,I,1
# activate,I,2
ERR,bno085_not_found,I,2
# activate,I,3
ERR,bno085_not_found,I,3
# scan_result,I0=0,I1=0,I2=0,I3=0
ERR,no_imu_online
```

阶段结论：

- 本次没有再出现拔掉 ST-Link 后那种持续重复启动横幅的现象，STM32 串口输出恢复稳定。
- 但是 IMU0 仍未恢复，扫描结果依旧为 `I0=0`。
- 如果当前目标是只保留 IMU0 工作，那么需要确认 IMU0 自己仍完整连接到 STM32，而不是在隔离其余 3 个 IMU 时也断开了 IMU0 必需线。

下一步核对 IMU0 单独连接：

```text
IMU0 3V3          -> 稳定 3.3V
IMU0 GND          -> STM32 GND / USB-TTL GND 共地
IMU0 SCL/SCK/RX   -> STM32 PA5
IMU0 SDA/MISO/TX  -> STM32 PA6
IMU0 ADDR/MOSI    -> STM32 PA7
IMU0 CS           -> STM32 PA0
IMU0 INT          -> STM32 PB0
IMU0 RST          -> STM32 PA8
IMU0 PS0/WAKE     -> 3.3V
IMU0 PS1          -> 3.3V
```

建议：

- 如果 IMU0 以上线都确认无误，下一步临时烧回单 IMU 备份固件再测一次 IMU0。
- 如果单 IMU 固件仍失败，说明 IMU0 当前接线已经和之前成功状态不一致，优先用万用表逐点量 `3V3/GND/PS0/PS1/CS/RST`。

## 2026-05-19 确认 IMU0 引脚后烧回单 IMU 固件复测

硬件确认：

- 用户确认 IMU0 相关引脚导通，模式脚/电源脚为 `3.3V`。

操作目的：

- 排除 IMU0 本身损坏或基础接线错误。
- 验证在后面 3 个 IMU 与 IMU0 隔离后，IMU0 是否能回到单 IMU 成功状态。

编译单 IMU 备份固件：

```bash
arduino-cli --config-file /tmp/arduino-config/arduino-cli.yaml compile --fqbn STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8 /tmp/LuxGlove_single_test
```

编译结果：

```text
Sketch uses 33436 bytes (51%) of program storage space. Maximum is 65536 bytes.
Global variables use 4372 bytes (21%) of dynamic memory, leaving 16108 bytes for local variables. Maximum is 20480 bytes.
```

烧录单 IMU 备份固件：

```bash
arduino-cli --config-file /tmp/arduino-config/arduino-cli.yaml upload --fqbn STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8,upload_method=OpenOCDSTLink /tmp/LuxGlove_single_test
```

烧录结果：

```text
** Programming Started **
** Programming Finished **
** Verify Started **
** Verified OK **
** Resetting Target **
```

串口验证命令：

```bash
timeout 12 python3 -u tools/bno085_serial_viewer.py /dev/ttyUSB0 --baud 115200
```

关键输出：

```text
imu=0 t=    10308 q=(-0.2869,-0.1753,+0.0554,+0.9401) ypr=(  +0.13,  +0.32,  +0.25) status=3
imu=0 t=    10318 q=(-0.2869,-0.1753,+0.0554,+0.9401) ypr=(  +0.13,  +0.32,  +0.25) status=3
imu=0 t=    10328 q=(-0.2869,-0.1753,+0.0554,+0.9401) ypr=(  +0.13,  +0.32,  +0.25) status=3
```

阶段结论：

- IMU0 已在单 IMU 备份固件下恢复姿态输出。
- 输出频率接近 `100Hz`，`status=3`。
- IMU0 的传感器、供电、模式脚、基础 SPI 接线当前有效。
- 之前 4 路失败不是因为 IMU0 本身坏了。

当前调试状态：

- 当前 STM32 板上烧录的是单 IMU 备份固件，而不是 4 路扫描固件。
- 这有利于继续做总线干扰定位：保持 IMU0 输出正常，然后逐步接回 IMU1/IMU2/IMU3。

下一步建议：

1. 保持当前单 IMU 固件和串口监视运行。
2. 先接回 IMU1 的 `3V3/GND/PS0/PS1/RST/SCK/MOSI/CS/INT`，暂时不要接 IMU1 的 `MISO`。
3. 观察 IMU0 输出是否继续正常。
4. 如果正常，再接 IMU1 的 `MISO`。
5. 如果接上 IMU1 的 `MISO` 后 IMU0 立刻停止输出或报错，说明 IMU1 的 MISO/模式/CS 存在总线占用问题。
6. 按同样方法逐个测试 IMU2 和 IMU3。

## 2026-05-19 接入第二颗 IMU 后的单 IMU 稳定性测试

硬件状态：

- IMU0 保持之前已经恢复成功的单 IMU 接线。
- 用户接入第二颗 IMU。
- STM32 当前先运行单 IMU 固件，用 IMU0 的连续输出判断第二颗 IMU 是否干扰共享 SPI 总线。

第一次串口观察命令：

```bash
timeout 10 python3 -u tools/bno085_serial_viewer.py /dev/ttyUSB0 --baud 115200
```

观察到的现象：

- IMU0 大部分时间仍能输出 `status=3` 的姿态数据。
- 串口中偶发出现：

```text
# waiting_for_bno085_event
# skip: BNO08x - Error decoding sensor event
```

- 偶发出现不可信四元数跳变，例如 `q=(+0.0000,+0.0000,+0.0000,+1.0000)` 或 `q=(+1.0000,+0.0000,+0.0000,+0.0000)`。

阶段判断：

- 第二颗 IMU 接上后，IMU0 没有彻底失联，说明供电和主 SPI 线没有立即把总线拉死。
- 但是单 IMU 固件只控制 IMU0 的 `CS=PA0`，没有主动控制 IMU1/IMU2/IMU3 的 CS。
- 新接入 IMU 的 CS 如果悬空或低电平，会偶发驱动共享 `MISO=PA6`，导致 IMU0 的 SPI 数据被污染。

临时处理：

- 在单 IMU 测试固件中增加其它 CS 脚的上电保护：

```cpp
static const uint8_t INACTIVE_CS_PINS[] = {PA1, PA2, PA3};

static void holdInactiveChipSelectsHigh() {
  for (uint8_t i = 0; i < sizeof(INACTIVE_CS_PINS); i++) {
    pinMode(INACTIVE_CS_PINS[i], OUTPUT);
    digitalWrite(INACTIVE_CS_PINS[i], HIGH);
  }
}
```

- 在 `SPI.begin()` 前调用 `holdInactiveChipSelectsHigh()`。
- 已把这版测试固件备份为：

```text
firmware_backups/finger_imu_firmware_single_imu_hold_extra_cs_2026-05-19.ino
```

编译命令：

```bash
arduino-cli --config-file /tmp/arduino-config/arduino-cli.yaml compile --fqbn STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8 /tmp/LuxGlove_single_test
```

编译结果：

```text
Sketch uses 33484 bytes (51%) of program storage space. Maximum is 65536 bytes.
Global variables use 4372 bytes (21%) of dynamic memory, leaving 16108 bytes for local variables. Maximum is 20480 bytes.
```

烧录命令：

```bash
arduino-cli --config-file /tmp/arduino-config/arduino-cli.yaml upload --fqbn STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8,upload_method=OpenOCDSTLink /tmp/LuxGlove_single_test
```

烧录结果：

```text
** Programming Started **
** Programming Finished **
** Verify Started **
** Verified OK **
** Resetting Target **
```

重新观察串口：

```bash
timeout 10 python3 -u tools/bno085_serial_viewer.py /dev/ttyUSB0 --baud 115200
```

关键输出：

```text
imu=0 t=    12047 q=(-0.0137,-0.1969,+0.0026,+0.9803) ypr=(  -0.08,  +0.03,  +0.17) status=3
imu=0 t=    12057 q=(-0.0137,-0.1969,+0.0026,+0.9803) ypr=(  -0.08,  +0.03,  +0.17) status=3
imu=0 t=    12067 q=(-0.0137,-0.1969,+0.0026,+0.9803) ypr=(  -0.08,  +0.03,  +0.17) status=3
```

阶段结论：

- 将 `PA1/PA2/PA3` 提前配置为输出高电平后，IMU0 输出明显稳定。
- 这说明第二颗 IMU 接入后的异常更像是未选中 CS 悬空造成的 SPI 总线冲突，而不是 IMU0 损坏。
- 多 IMU 方案里，所有 IMU 的 CS 都必须由 STM32 控制，并且在任何复位或 SPI 通信前先全部拉高。

当前状态：

- 当前板子烧录的是“单 IMU + 其它 CS 拉高保护”的临时测试固件。
- 该固件仍只读取 IMU0，不会读取 IMU1。
- 这一步的目的只是验证接入第二颗 IMU 后，IMU0 是否还能稳定工作。

下一步建议：

1. 确认第二颗 IMU 的 `CS` 已接到 `PA1`，并且不是悬空。
2. 如果第二颗 IMU 的 `MISO` 已经接到共享 `PA6`，当前测试说明 `CS` 拉高保护能抑制总线冲突。
3. 下一步再切回 4 路扫描固件，测试 `IMU0/IMU1` 是否都能被扫描到。
4. 如果 4 路扫描仍失败，优先检查 IMU1 的 `PS0/PS1=3.3V`、`RST=PA8`、`CS=PA1`、`INT=PB1`。

## 2026-05-19 切回 4 路扫描固件与 IMU1 单独验证

操作目的：

- 第二颗 IMU 接入后，先确认 4 路扫描固件能否识别 `IMU0/IMU1`。
- 如果 4 路扫描失败，再用单 IMU 固件改引脚的方式直接验证第二颗 IMU 本体。

编译 4 路扫描固件：

```bash
arduino-cli --config-file /tmp/arduino-config/arduino-cli.yaml compile --fqbn STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8 finger_imu_firmware/
```

编译结果：

```text
Sketch uses 34564 bytes (52%) of program storage space. Maximum is 65536 bytes.
Global variables use 4476 bytes (21%) of dynamic memory, leaving 16004 bytes for local variables. Maximum is 20480 bytes.
```

烧录 4 路扫描固件：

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

串口观察命令：

```bash
timeout 12 python3 -u tools/bno085_serial_viewer.py /dev/ttyUSB0 --baud 115200
```

观察到的现象：

```text
ERR,no_active_imu
ERR,no_active_imu
```

随后打开交互式串口监视并发送重新扫描命令：

```bash
python3 -u tools/bno085_serial_viewer.py /dev/ttyUSB0 --baud 115200
```

输入：

```text
s
```

关键输出：

```text
# scan_start
# activate,I,0
ERR,bno085_not_found,I,0
# activate,I,1
ERR,bno085_not_found,I,1
# activate,I,2
ERR,bno085_not_found,I,2
# activate,I,3
ERR,bno085_not_found,I,3
# scan_result,I0=0,I1=0,I2=0,I3=0
ERR,no_imu_online
```

阶段判断：

- 4 路扫描固件当前不能作为硬件好坏判断依据。
- 因为同一接线状态下，单 IMU 保护版固件可以稳定读取 IMU0。
- 后续需要单独排查 4 路扫描固件的初始化/重复扫描流程。

回烧 IMU0 单 IMU 保护版固件做对照：

```bash
arduino-cli --config-file /tmp/arduino-config/arduino-cli.yaml upload --fqbn STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8,upload_method=OpenOCDSTLink /tmp/LuxGlove_single_test
```

串口验证：

```bash
timeout 10 python3 -u tools/bno085_serial_viewer.py /dev/ttyUSB0 --baud 115200
```

关键输出：

```text
imu=0 t=     7709 q=(-0.0081,-0.1993,+0.0016,+0.9799) ypr=(  +0.01,  +0.14,  -0.02) status=3
imu=0 t=     7718 q=(-0.0081,-0.1993,+0.0016,+0.9799) ypr=(  +0.01,  +0.14,  -0.02) status=3
```

补充对照：

- 临时测试“单 IMU 固件提前把 `PA0/PA1/PA2/PA3` 全部拉高”，仍然可以稳定读取 IMU0。
- 结论：4 路扫描失败不是因为 `PA0` 提前配置成输出高电平。

IMU1 单独验证固件：

- 以单 IMU 成功固件为基础，仅把目标引脚切到第二颗 IMU：

```cpp
static const uint8_t BNO08X_CS = PA1;
static const uint8_t BNO08X_INT = PB1;
static const int8_t BNO08X_RESET = PA8;
static const uint8_t INACTIVE_CS_PINS[] = {PA0, PA2, PA3};
```

- 该临时固件已备份为：

```text
firmware_backups/finger_imu_firmware_single_imu1_probe_2026-05-19.ino
```

编译 IMU1 单独验证固件：

```bash
arduino-cli --config-file /tmp/arduino-config/arduino-cli.yaml compile --fqbn STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8 /tmp/LuxGlove_single_imu1
```

编译结果：

```text
Sketch uses 33496 bytes (51%) of program storage space. Maximum is 65536 bytes.
Global variables use 4372 bytes (21%) of dynamic memory, leaving 16108 bytes for local variables. Maximum is 20480 bytes.
```

烧录 IMU1 单独验证固件：

```bash
arduino-cli --config-file /tmp/arduino-config/arduino-cli.yaml upload --fqbn STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8,upload_method=OpenOCDSTLink /tmp/LuxGlove_single_imu1
```

串口验证：

```bash
timeout 10 python3 -u tools/bno085_serial_viewer.py /dev/ttyUSB0 --baud 115200
```

关键输出：

```text
imu=0 t=     9509 q=(-0.1376,-0.5496,+0.0952,+0.8185) ypr=(  -0.01,  +0.13,  +0.28) status=3
imu=0 t=     9519 q=(-0.1376,-0.5496,+0.0952,+0.8185) ypr=(  -0.01,  +0.13,  +0.28) status=3
imu=0 t=     9530 q=(-0.1376,-0.5496,+0.0952,+0.8185) ypr=(  -0.01,  +0.13,  +0.28) status=3
```

注意：

- 串口查看器显示 `imu=0` 是因为这版临时固件仍使用单 IMU 输出格式 `T,...`。
- 实际读取的是物理第二颗 IMU，也就是 `CS=PA1 / INT=PB1` 的 IMU1。

阶段结论：

- IMU1 本体、`CS=PA1`、`INT=PB1`、共享 `SCK/MISO/MOSI/RST` 当前有效。
- 当前两颗 IMU 分别单独读取都成功。
- 4 路扫描固件失败更偏向软件初始化/多次切换流程问题，而不是第二颗 IMU 接线错误。

当前状态：

- STM32 当前烧录的是 IMU1 单独验证固件。
- 当前串口输出对应物理 IMU1，不是 IMU0。

下一步建议：

1. 先不要改动 IMU0/IMU1 已经验证成功的线。
2. 接第三颗 IMU 时，建议先按同样方法烧录 `CS=PA2 / INT=PB10` 的单 IMU 验证固件。
3. 三颗分别单独验证成功后，再集中修 4 路扫描/切换固件。

## 2026-05-19 打通 IMU0 + IMU1 共同接入链路

操作目的：

- 在不接入第 3、第 4 颗 IMU 的情况下，先验证 IMU0 和 IMU1 同时接在共享 SPI 总线上时，STM32 是否能在同一套固件中分别读取两颗。
- 当前目标不是最终的真双路连续流，而是先打通“两颗共线、分别可读”的链路。

当前硬件接线：

```text
共享线：
3V3 / GND / SCK=PA5 / MISO=PA6 / MOSI=PA7 / RST=PA8
PS0/WAKE=3.3V / PS1=3.3V

IMU0：
CS=PA0 / INT=PB0

IMU1：
CS=PA1 / INT=PB1
```

软件判断：

- Adafruit BNO08x Arduino 库内部使用单个 SH2/SPI 会话状态。
- 不能直接用一个库实例同时维护两颗 BNO085 的持续会话。
- 因此本阶段新增 `finger_imu_dual_firmware/`：轮流激活 IMU0 和 IMU1，每个窗口读取 20 条姿态数据。
- 输出格式使用 `I,<id>,T,...`，串口查看器会显示为 `imu=0` 或 `imu=1`。

第一次双 IMU 轮询固件测试：

```bash
arduino-cli --config-file /tmp/arduino-config/arduino-cli.yaml compile --fqbn STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8 finger_imu_dual_firmware/
```

编译结果：

```text
Sketch uses 34168 bytes (52%) of program storage space. Maximum is 65536 bytes.
Global variables use 4396 bytes (21%) of dynamic memory, leaving 16084 bytes for local variables. Maximum is 20480 bytes.
```

烧录命令：

```bash
arduino-cli --config-file /tmp/arduino-config/arduino-cli.yaml upload --fqbn STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8,upload_method=OpenOCDSTLink finger_imu_dual_firmware/
```

串口观察：

```bash
timeout 20 python3 -u tools/bno085_serial_viewer.py /dev/ttyUSB0 --baud 115200
```

失败现象：

```text
# activate,I,0
ERR,bno085_not_found,I,0
# activate,I,1
ERR,bno085_not_found,I,1
```

阶段判断：

- 由于 IMU0 和 IMU1 单独固件都能成功读取，硬件接线不是首要怀疑点。
- 更像是 Adafruit 库重复 `begin_SPI()` 打开新 SH2 会话时，没有关闭旧 SH2 会话导致状态卡住。

固件修正：

- 在双 IMU 轮询固件中加入：

```cpp
#include "sh2.h"

static bool sh2SessionOpen = false;

static void closeActiveSession() {
  if (!sh2SessionOpen) {
    return;
  }

  sh2_close();
  sh2SessionOpen = false;
  delay(10);
}
```

- 每次切换 IMU 前调用 `closeActiveSession()`。
- 每个 IMU 读取窗口结束后也调用 `closeActiveSession()`。
- 这样每次重新 `begin_SPI()` 前都会清理上一颗 BNO085 的 SH2/SHTP 状态。

修正后重新编译：

```bash
arduino-cli --config-file /tmp/arduino-config/arduino-cli.yaml compile --fqbn STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8 finger_imu_dual_firmware/
```

编译结果：

```text
Sketch uses 34316 bytes (52%) of program storage space. Maximum is 65536 bytes.
Global variables use 4404 bytes (21%) of dynamic memory, leaving 16076 bytes for local variables. Maximum is 20480 bytes.
```

重新烧录：

```bash
arduino-cli --config-file /tmp/arduino-config/arduino-cli.yaml upload --fqbn STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8,upload_method=OpenOCDSTLink finger_imu_dual_firmware/
```

烧录结果：

```text
** Programming Started **
** Programming Finished **
** Verify Started **
** Verified OK **
** Resetting Target **
```

串口验证：

```bash
timeout 20 python3 -u tools/bno085_serial_viewer.py /dev/ttyUSB0 --baud 115200
```

IMU1 关键输出：

```text
# bno085_found,I,1
# product,I,1,part,10004148,version,3.2.13,build,6
# product,I,1,part,10003606,version,1.2.4,build,230
# product,I,1,part,10003254,version,4.4.3,build,485
# product,I,1,part,10003171,version,4.2.10,build,548
# bno085_was_reset,I,1
imu=1 t=     8483 q=(-0.1340,-0.5472,+0.0892,+0.8214) ypr=(  +0.04,  +0.25,  -0.02) status=3
imu=1 t=     8490 q=(-0.1340,-0.5472,+0.0892,+0.8214) ypr=(  +0.04,  +0.26,  -0.02) status=3
# window_done,I,1,samples,20
```

IMU0 关键输出：

```text
# activate,I,0
# bno085_found,I,0
# product,I,0,part,10004148,version,3.2.13,build,6
# product,I,0,part,10003606,version,1.2.4,build,230
# product,I,0,part,10003254,version,4.4.3,build,485
# product,I,0,part,10003171,version,4.2.10,build,548
# bno085_was_reset,I,0
imu=0 t=    10400 q=(+0.0059,-0.1833,-0.0011,+0.9830) ypr=(  +0.08,  +0.09,  -0.21) status=3
imu=0 t=    10407 q=(+0.0059,-0.1833,-0.0011,+0.9830) ypr=(  +0.08,  +0.09,  -0.22) status=3
# window_done,I,0,samples,20
```

后续循环也持续看到：

```text
# activate,I,1
# bno085_found,I,1
imu=1 ... status=3
# window_done,I,1,samples,20
# activate,I,0
# bno085_found,I,0
imu=0 ... status=3
# window_done,I,0,samples,20
```

阶段结论：

- IMU0 和 IMU1 已经在同一共享 SPI 总线上共同接入成功。
- 两颗 IMU 都能在同一套固件中被识别，并分别输出 `status=3` 的姿态数据。
- 当前实现是“轮询窗口读取”，不是最终的真双路连续流。
- 对于下一步 4 颗 IMU 接入，可以先沿用同样思路扩展为 4 路轮询；如果后面需要四颗同时高频连续输出，再考虑改造 BNO08x/SH2 驱动为多实例会话。

当前状态：

- STM32 当前烧录的是：

```text
finger_imu_dual_firmware/
```

- 当前串口会轮流输出 `imu=0` 和 `imu=1`。

下一步建议：

1. 保持 IMU0/IMU1 当前接线不动。
2. 接上 IMU2 和 IMU3 前，先确认它们的 `CS` 和 `INT` 分别接到规划引脚：
   - IMU2：`CS=PA2 / INT=PB10`
   - IMU3：`CS=PA3 / INT=PB11`
3. 4 颗一起接好后，把双 IMU 轮询固件扩展为 4 IMU 轮询固件，优先验证四颗都能输出 `status=3`。

## 2026-05-20 四 IMU 轮询固件验证

目标：在同一条 SPI 总线上接入 4 颗 BNO085，先验证 `IMU0..IMU3` 都能被 STM32F103C8T6 轮询读取。

本次固件：

```text
finger_imu_quad_firmware/
```

接线约定：

```text
共享 SPI/控制线:
RST  -> PA8
SCK  -> PA5
MISO -> PA6
MOSI -> PA7
3V3/GND 共用
PS0/WAKE -> 3V3
PS1      -> 3V3

IMU0: CS=PA0 / INT=PB0
IMU1: CS=PA1 / INT=PB1
IMU2: CS=PA2 / INT=PB10
IMU3: CS=PA3 / INT=PB11

USB-TTL:
RX -> STM32 PA9
TX -> STM32 PA10
GND -> STM32 GND
```

编译命令：

```bash
arduino-cli --config-file /tmp/arduino-config/arduino-cli.yaml compile --fqbn STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8 finger_imu_quad_firmware/
```

编译结果：

```text
Sketch uses 34404 bytes (52%) of program storage space. Maximum is 65536 bytes.
Global variables use 4468 bytes (21%) of dynamic memory, leaving 16012 bytes for local variables. Maximum is 20480 bytes.
```

烧录命令：

```bash
arduino-cli --config-file /tmp/arduino-config/arduino-cli.yaml upload --fqbn STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8,upload_method=OpenOCDSTLink finger_imu_quad_firmware/
```

烧录结果：

```text
** Programming Started **
** Programming Finished **
** Verify Started **
** Verified OK **
** Resetting Target **
```

第一次四 IMU 串口验证命令：

```bash
timeout 30 python3 -u tools/bno085_serial_viewer.py /dev/ttyUSB0 --baud 115200
```

现象：

```text
# bno085_found,I,3
imu=3 ... status=3
# bno085_found,I,0
imu=0 ... status=3
# activate,I,1
ERR,bno085_not_found,I,1
# bno085_found,I,2
imu=2 ... status=3
```

判断：IMU0/IMU2/IMU3 正常，IMU1 失败。为了排除四路固件问题，重新烧录已验证过的双 IMU 固件，在四颗都接入的条件下测试 IMU0/IMU1。

双 IMU 复测命令：

```bash
arduino-cli --config-file /tmp/arduino-config/arduino-cli.yaml upload --fqbn STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8,upload_method=OpenOCDSTLink finger_imu_dual_firmware/
timeout 20 python3 -u tools/bno085_serial_viewer.py /dev/ttyUSB0 --baud 115200
```

双 IMU 复测现象：

```text
# bno085_found,I,0
imu=0 ... status=3
# activate,I,1
ERR,bno085_not_found,I,1
```

结论：问题不在四 IMU 固件数组扩展，而在 IMU1 这一路硬件连接。

随后烧录 IMU1 单颗探测固件：

```bash
arduino-cli --config-file /tmp/arduino-config/arduino-cli.yaml upload --fqbn STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8,upload_method=OpenOCDSTLink /tmp/LuxGlove_single_imu1
timeout 12 python3 -u tools/bno085_serial_viewer.py /dev/ttyUSB0 --baud 115200
```

用户检查后发现：IMU1 的 `CS` 和 `INT` 漏接。补接 `CS=PA1 / INT=PB1` 后，IMU1 单颗探测成功：

```text
imu=0 t=10341 q=(-0.1771,+0.2696,-0.0505,+0.9452) ypr=(-0.07,-0.00,-0.11) status=3
```

注意：这里串口查看器显示 `imu=0` 是因为 `/tmp/LuxGlove_single_imu1` 使用旧单 IMU 输出格式 `T,...`，查看器会默认标为 0；实际烧录的单颗探测固件使用的是 `CS=PA1 / INT=PB1`，对应物理 IMU1。

补接 IMU1 后，重新烧录四 IMU 固件：

```bash
arduino-cli --config-file /tmp/arduino-config/arduino-cli.yaml upload --fqbn STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8,upload_method=OpenOCDSTLink finger_imu_quad_firmware/
timeout 30 python3 -u tools/bno085_serial_viewer.py /dev/ttyUSB0 --baud 115200
```

最终四 IMU 验证关键输出：

```text
# bno085_found,I,3
imu=3 ... status=3
# bno085_found,I,0
imu=0 ... status=3
# bno085_found,I,1
imu=1 ... status=3
# bno085_found,I,2
imu=2 ... status=3
```

后续 30 秒窗口内继续看到 `imu=0/1/2/3` 轮流输出，未再出现 `ERR,bno085_not_found`。

阶段结论：

- 四颗 BNO085 已经能在同一条 SPI 总线上通过不同 `CS/INT` 被轮询读取。
- 当前 STM32 上烧录的是 `finger_imu_quad_firmware/`。
- 当前方案是“轮询窗口读取”，每颗被选中时以 100 Hz report interval 输出约 20 个样本，然后切换下一颗。
- 这个固件适合四颗 IMU 的硬件 bring-up 和单根手指 demo 验证；后续整手 15 颗 IMU 不建议沿用这种 `sh2_close()` 后重开会话的方式做最终实时控制。

注意点：

- BNO085 的 `PS0/WAKE` 和 `PS1` 必须保持 3.3V，进入 SPI 模式。
- 多 IMU 共享 SPI 时，每颗 IMU 的 `CS` 必须单独接到 MCU，不可并联。
- `INT` 建议每颗单独接到 MCU；当前固件每颗使用独立 `INT`。
- 调试失败时先看 `ERR,bno085_not_found,I,x` 中的编号，再检查对应编号的 `CS/INT/3V3/GND/SPI/RST`。

## 2026-05-20 BNO085 四 IMU 多实例方案

目标：解决四 IMU 轮询固件中每次切换都要 `sh2_close()` / `begin_SPI()` 的问题，让 4 颗 BNO085 各自保持独立 SH2/SHTP 会话，实现低延时连续服务。

新增固件：

```text
finger_imu_multi_instance_firmware/
```

核心改动：

- 从 Adafruit BNO08x/Hillcrest SH2 库复制一份协议栈到固件目录内，不修改全局 Arduino 库。
- 将 `shtp.c` 的 `MAX_INSTANCES` 从 1 改为 4。
- 将 `sh2.c` 的单个全局 `_sh2` 改为 4 个实例数组，并增加：

```c
int sh2_select(uint8_t instance);
uint8_t sh2_current(void);
```

- 新增 `LuxBNO08xMulti` C++ 封装，每颗 IMU 保存自己的：
  - `CS`
  - `INT`
  - `sh2_Hal_t`
  - reset 标志
  - sensor event 解码目标
- 共享 SPI 线仍为：

```text
SCK  -> PA5
MISO -> PA6
MOSI -> PA7
RST  -> PA8
PS0/WAKE -> 3V3
PS1      -> 3V3
```

每颗 IMU 独立：

```text
IMU0: CS=PA0 / INT=PB0
IMU1: CS=PA1 / INT=PB1
IMU2: CS=PA2 / INT=PB10
IMU3: CS=PA3 / INT=PB11
```

编译命令：

```bash
arduino-cli --config-file /tmp/arduino-config/arduino-cli.yaml compile --fqbn STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8 finger_imu_multi_instance_firmware/
```

最终编译结果：

```text
Sketch uses 29328 bytes (44%) of program storage space. Maximum is 65536 bytes.
Global variables use 12680 bytes (61%) of dynamic memory, leaving 7800 bytes for local variables. Maximum is 20480 bytes.
```

烧录命令：

```bash
arduino-cli --config-file /tmp/arduino-config/arduino-cli.yaml upload --fqbn STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8,upload_method=OpenOCDSTLink finger_imu_multi_instance_firmware/
```

烧录结果：

```text
** Programming Started **
** Programming Finished **
** Verify Started **
** Verified OK **
** Resetting Target **
```

串口验证命令：

```bash
timeout 40 python3 -u tools/bno085_serial_viewer.py /dev/ttyUSB0 --baud 115200
```

第一次多实例尝试：

- 四颗都能 `multi_begin` 成功。
- 四颗都能读到 Product ID。
- 但进入主循环后 `I0_samples..I3_samples` 一直为 0。

调试计数器输出示例：

```text
# stats,ms,4437,I0_samples,0,I0_max_gap_ms,0,I0_int,0,I0_rx,4,I0_tx,3,I0_tx_no_int,2,I0_last_len,68,...
```

判断：

- `rx=4` 说明初始化阶段能收到包。
- `tx_no_int=2` 说明 `enableReport()` 相关配置包是在 INT 未就绪时发出的，设备大概率没有接受。
- 原因是多实例初始化时先查询 Product ID，消耗了复位后可写窗口；之后 INT 变高，`enableReport()` 配置没有真正进入设备。

修正：

- 多实例快速固件暂时跳过 Product ID 查询。
- 初始化后直接 `enableReport(SH2_GAME_ROTATION_VECTOR, 10000)`。
- Product ID 查询保留在慢速 bring-up 固件中；多实例实时固件优先保证 report 配置和连续输出。

最终输出：

```text
# LuxGlove BNO085 quad SPI multi-instance demo
# multi_begin,I,0
# bno085_found,I,0
# report_enabled,I,0,interval_us,10000
# multi_begin,I,1
# bno085_found,I,1
# report_enabled,I,1,interval_us,10000
# multi_begin,I,2
# bno085_found,I,2
# report_enabled,I,2,interval_us,10000
# multi_begin,I,3
# bno085_found,I,3
# report_enabled,I,3,interval_us,10000
```

四路姿态输出示例：

```text
imu=0 t=462 q=(+0.0342,+0.0244,+0.0009,+0.9991) ypr=(+0.00,-0.00,+0.00) status=3
imu=2 t=466 q=(-0.0139,+0.1350,-0.0019,+0.9907) ypr=(+0.00,-0.00,+0.00) status=3
imu=3 t=472 q=(+0.1774,-0.1199,-0.0218,+0.9766) ypr=(+0.00,-0.00,+0.00) status=3
imu=1 t=479 q=(-0.1651,+0.2720,-0.0474,+0.9468) ypr=(+0.00,+0.00,+0.00) status=3
```

性能统计：

```text
# stats,ms,1000,I0_samples,55,I0_max_gap_ms,23,...,I1_samples,54,...,I2_samples,54,...,I3_samples,54,...
# stats,ms,11005,I0_samples,98,I0_max_gap_ms,39,...,I1_samples,98,I1_max_gap_ms,46,...,I2_samples,98,I2_max_gap_ms,46,...,I3_samples,96,I3_max_gap_ms,59
```

阶段结论：

- 四颗 BNO085 多实例 SH2/SHTP 会话已经打通。
- 当前固件不再做秒级 `begin_SPI()` 重初始化，四颗能同时保持 report 输出。
- 实测每颗 IMU 内部服务样本约 96-99 Hz。
- 当前串口打印限速为每颗约 20 Hz，避免 115200 串口被四路完整四元数/YPR 文本打满。
- 如果后续需要上位机每颗 50-100 Hz 实时接收，建议把串口波特率提高到 460800 或 921600，或改为二进制帧。

注意点：

- 当前多实例固件为了保证连续 report，暂时不在初始化阶段读取 Product ID。
- 如果后续需要 Product ID，可在 report 配置成功且 INT 持续活跃后再做低优先级查询。
- `PS0/WAKE` 当前仍固定接 3V3；如果后续需要更严格的 host-write 时序，可能需要把 WAKE 改为 MCU 控制脚。

## 2026-05-20 单根手指 4 IMU 姿态映射 + 串口 460800

目标：

- 基于当前四 BNO085 多实例固件，输出单根手指的 3 个相对关节角。
- 串口波特率从 115200 提高到 460800，给四路 IMU 输出和手指映射输出留出带宽。

固件文件：

- `finger_imu_multi_instance_firmware/finger_imu_multi_instance_firmware.ino`

接线保持四 IMU 共享 SPI：

```text
STM32 PA5  -> BNO085 SCK
STM32 PA6  -> BNO085 MISO
STM32 PA7  -> BNO085 MOSI
STM32 PA8  -> BNO085 RST
3V3        -> BNO085 VIN/3V3, PS0/WAKE, PS1
GND        -> BNO085 GND

IMU0 CS=PA0  INT=PB0
IMU1 CS=PA1  INT=PB1
IMU2 CS=PA2  INT=PB10
IMU3 CS=PA3  INT=PB11
```

当前单根手指安装假设：

```text
IMU0 -> 手掌/指根参考
IMU1 -> 近节指骨
IMU2 -> 中节指骨
IMU3 -> 远节指骨
```

关节相对姿态映射：

```text
MCP = inverse(q0) * q1
PIP = inverse(q1) * q2
DIP = inverse(q2) * q3
```

当前固件先取相对姿态的 `pitch` 作为弯曲角，同时在原始 `F` 行里输出每个关节的 `YPR`，用于后续实际弯手指时确认真实弯曲轴和正负号。

校准方式：

- 固件启动后，四颗 IMU 都收到第一帧姿态数据时会自动记录一次手指零位，串口输出 `# finger_zero_auto`。
- 手指伸直时，也可以在串口发送 `c`，手动重新记录四颗 IMU 的零位和三段关节零位，串口输出 `# finger_zero_set`。
- `p` 暂停/恢复采样输出，`r` 重新初始化四颗 IMU。

编译命令：

```bash
arduino-cli --config-file /tmp/arduino-config/arduino-cli.yaml compile --fqbn STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8 finger_imu_multi_instance_firmware/
```

编译结果：

```text
Sketch uses 30524 bytes (46%) of program storage space. Maximum is 65536 bytes.
Global variables use 12728 bytes (62%) of dynamic memory, leaving 7752 bytes for local variables. Maximum is 20480 bytes.
```

烧录命令：

```bash
arduino-cli --config-file /tmp/arduino-config/arduino-cli.yaml upload --fqbn STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8,upload_method=OpenOCDSTLink finger_imu_multi_instance_firmware/
```

烧录结果：

```text
** Programming Started **
** Programming Finished **
** Verify Started **
** Verified OK **
** Resetting Target **
```

串口验证命令：

```bash
timeout 35 python3 -u tools/bno085_serial_viewer.py /dev/ttyUSB0 --baud 460800
```

`tools/bno085_serial_viewer.py` 的默认波特率也已同步改为 460800，后续可以省略 `--baud 460800`。

注意：切换波特率和烧录复位期间，串口工具前面可能会看到少量 `# skip:` 乱码行，这是旧 115200 输出或复位瞬间残留数据，不代表 460800 失败。复位后出现正常 `imu=` 和 `finger` 行即为有效。

手指映射输出示例：

```text
finger t=13122 mcp=  -0.12 pip=  -0.07 dip=  +0.28 total=  +0.09
```

四 IMU 性能统计示例：

```text
# stats,ms,14010,I0_samples,100,I0_max_gap_ms,13,I0_int,0,I0_rx,1359,I0_tx,2,I0_tx_no_int,0,I0_last_len,21,I1_samples,100,I1_max_gap_ms,13,I1_int,1,I1_rx,1363,I1_tx,2,I1_tx_no_int,0,I1_last_len,21,I2_samples,100,I2_max_gap_ms,12,I2_int,0,I2_rx,1357,I2_tx,2,I2_tx_no_int,0,I2_last_len,21,I3_samples,100,I3_max_gap_ms,12,I3_int,0,I3_rx,1359,I3_tx,2,I3_tx_no_int,0,I3_last_len,21
```

更新查看工具默认波特率后，直接运行：

```bash
timeout 6 python3 -u tools/bno085_serial_viewer.py /dev/ttyUSB0
```

输出确认：

```text
# opened /dev/ttyUSB0 at 460800
finger t=193464 mcp=  -0.36 pip=  -0.13 dip=  +0.12 total=  -0.38
imu=1 t=193470 q=(-0.1636,+0.2693,-0.0475,+0.9479) ypr=(  -0.07,  -0.04,  +0.08) status=3
# stats,ms,199111,I0_samples,100,I0_max_gap_ms,13,...,I1_samples,100,I1_max_gap_ms,12,...,I2_samples,99,I2_max_gap_ms,11,...,I3_samples,100,I3_max_gap_ms,18,...
```

`timeout` 到时退出会返回 124，属于主动停止串口抓取，不是固件或串口故障。

阶段结论：

- 4 颗 BNO085 多实例读取链路继续保持正常。
- 串口 460800 已烧录并验证可用。
- 每颗 IMU 内部服务样本约 100 Hz，当前串口打印每颗约 20 Hz，手指关节映射输出约 50 Hz。
- 单根手指 4 IMU 姿态映射已经接入固件和串口查看工具。
- 下一步实测弯曲单根手指，观察 `MCP/PIP/DIP` 以及 `MCP_YPR/PIP_YPR/DIP_YPR`，确认弯曲轴是否应继续使用 `pitch`，以及角度正负号是否需要反向。

## 2026-05-20 PyQt 上位机初版

目标：

- 用 PyQt 做一个 LuxGlove 上位机，把串口连接、IMU 状态、手指模拟位置、校准/暂停/重初始化命令、MuJoCo 模型启动都集中到一个界面里。
- 上位机负责独占串口读取 STM32 输出，MuJoCo 查看器不再直接打开串口，避免两个进程抢 `/dev/ttyUSB0`。

新增文件：

```text
tools/luxglove_imu_protocol.py        # 复用串口协议解析：I/F/stats/status
tools/luxglove_host_app.py            # PyQt 上位机主界面
tools/mujoco_single_finger_viewer.py  # MuJoCo 单指 UDP 查看器
requirements-host.txt                 # 上位机依赖
```

上位机功能：

- 刷新串口列表，连接/断开 `/dev/ttyUSB0`，默认波特率 `460800`。
- 发送固件命令：
  - `c`：手指伸直零位校准
  - `p`：暂停/继续
  - `r`：重初始化四颗 IMU
  - `?`：查询固件命令帮助
- 显示 IMU0-IMU3 在线状态、最近数据 age、每秒样本数、最大间隔、YPR。
- 显示 MCP/PIP/DIP/TOTAL 角度。
- 用 2D 手指骨架显示当前单指模拟位置，并标出 IMU0-IMU3。
- 从界面选择 MuJoCo XML 并启动模型查看器。
- 上位机收到 `F,...` 手指帧后通过 UDP `127.0.0.1:5010` 发送角度给 MuJoCo 查看器。

安装依赖：

```bash
python3 -m pip install --user -r requirements-host.txt
```

本机依赖状态：

```text
pyserial 已存在
mujoco 已存在
PyQt6 已安装成功
```

启动上位机：

```bash
python3 tools/luxglove_host_app.py
```

默认 MuJoCo 模型路径：

```text
/home/luxsan_aard/Documents/DoGlove/DOGlove/hand_meshes/leap_hand/scene.xml
```

可单独启动 MuJoCo 查看器：

```bash
python3 tools/mujoco_single_finger_viewer.py \
  --model /home/luxsan_aard/Documents/DoGlove/DOGlove/hand_meshes/leap_hand/scene.xml \
  --host 127.0.0.1 \
  --port 5010
```

验证：

```bash
python3 -m py_compile tools/luxglove_imu_protocol.py tools/bno085_serial_viewer.py tools/luxglove_host_app.py tools/mujoco_single_finger_viewer.py
```

结果：通过。

重构串口查看器后，继续用当前 STM32 输出做短抓验证：

```bash
timeout 3 python3 -u tools/bno085_serial_viewer.py /dev/ttyUSB0
```

输出确认仍能解析 `imu=`、`finger` 和 `# stats` 行，示例：

```text
# opened /dev/ttyUSB0 at 460800
finger t=2357057 mcp=  +0.40 pip=  -0.48 dip=  +0.01 total=  -0.07
# stats,ms,2357364,I0_samples,100,...,I1_samples,101,...,I2_samples,100,...,I3_samples,100,...
```

无桌面窗口初始化检查：

```bash
QT_QPA_PLATFORM=offscreen python3 -c "import sys; sys.path.insert(0,'tools'); from PyQt6 import QtWidgets; from luxglove_host_app import LuxGloveHostWindow; app=QtWidgets.QApplication([]); window=LuxGloveHostWindow(); print(window.windowTitle()); window.close()"
```

输出：

```text
LuxGlove IMU 上位机
```

MuJoCo XML 加载检查：

```bash
python3 -c "import mujoco; model=mujoco.MjModel.from_xml_path('/home/luxsan_aard/Documents/DoGlove/DOGlove/hand_meshes/leap_hand/scene.xml'); print('nu', model.nu, 'nq', model.nq)"
```

输出：

```text
nu 16 nq 16
```

LeapHand actuator 名称检查：

```bash
python3 -c "import mujoco; m=mujoco.MjModel.from_xml_path('/home/luxsan_aard/Documents/DoGlove/DOGlove/hand_meshes/leap_hand/scene.xml'); print([mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_ACTUATOR, i) for i in range(m.nu)])"
```

输出：

```text
['1', '0', '2', '3', '5', '4', '6', '7', '9', '8', '10', '11', '12', '13', '14', '15']
```

阶段结论：

- PyQt 上位机初版已经完成，能集中触发当前固件支持的 IMU 交互命令。
- 上位机与 MuJoCo 之间采用 UDP 发送 `mcp_deg/pip_deg/dip_deg`，避免串口被多个进程同时打开。
- 默认 LeapHand 模型存在，MuJoCo 能加载，食指 actuator 映射为 `MCP=1, PIP=0, DIP=2, TIP=3`。
- 下一步需要在桌面环境中运行 `python3 tools/luxglove_host_app.py`，连接 `/dev/ttyUSB0` 后实际点击”打开模型”，确认 3D 手指跟随 4 IMU 弯曲。

### PyQt drawText 兼容性修复

首次在桌面运行 `python3 tools/luxglove_host_app.py` 时崩溃：

```text
TypeError: arguments did not match any overloaded call:
  drawText(self, rectangle: QRect, flags: int, text: str|None): argument 2 has unexpected type 'str'
```

原因：`FingerCanvas.paintEvent` 第 248 行 `drawText(QRect, text)` 缺少 `flags` 参数。PyQt6 的 `drawText(QRect, ...)` 重载必须传 3 个参数 `(QRect, flags, text)`。

修正：

```python
# 修正前
painter.drawText(
    rect.adjusted(12, 8, -12, -8),
    f”MCP {self._angles['mcp']:+.1f} deg   “
    ...,
)

# 修正后
painter.drawText(
    rect.adjusted(12, 8, -12, -8),
    QtCore.Qt.AlignmentFlag.AlignLeft | QtCore.Qt.AlignmentFlag.AlignTop,
    f”MCP {self._angles['mcp']:+.1f} deg   “
    ...,
)
```

修正后上位机可正常启动并显示界面。

## 2026-05-20 IMU2 偶发初始化失败 + 延时评估

### IMU2 偶发初始化失败

上位机和 MuJoCo 突然不更新，串口查看发现 IMU2 没有数据：

```text
I2_samples,0,I2_rx,2,I2_tx,2,I2_tx_no_int,2,I2_last_len,5
```

说明 IMU2 在上电初始化时偶发失败，`tx_no_int=2` 表示两次 `enableReport` 都在 INT 未就绪时发出。

通过 ST-Link 复位 STM32 后，IMU2 重新初始化成功，四颗全部恢复 100Hz 输出。

根因：多实例固件初始化阶段每颗 IMU 的 INT 低电平窗口很短，如果时序不对就会错过。当前没有自动重试逻辑，后续应加"初始化失败时单独重试该路"。

临时解决方法：`r` 命令重初始化，或 ST-Link 复位。

### 延时评估（18 秒实测）

测试条件：4 颗 BNO085，多实例固件，串口 460800。

```text
=== IMU 内部采样间隔（固件时间戳） ===
  IMU0: min=49ms max=68ms avg=54.4ms p50=51ms p95=61ms
  IMU1: min=49ms max=68ms avg=54.0ms p50=51ms p95=60ms
  IMU2: min=49ms max=69ms avg=51.6ms p50=50ms p95=60ms
  IMU3: min=49ms max=62ms avg=52.9ms p50=50ms p95=60ms

=== IMU 串口输出频率 ===
  IMU0: 18.4 Hz
  IMU1: 18.5 Hz
  IMU2: 19.4 Hz
  IMU3: 18.9 Hz

=== 手指映射输出 ===
  输出频率：49.8 Hz
  输出间隔：p50=20ms p95=22ms max=28.6ms
  全部在 40ms 以内

=== 端到端延时估算 ===
  IMU 采集 → 固件计算 → 串口发出：~20ms
  串口传输到 PC（460800）：每行 <1ms
  PC 解析 + UDP 到 MuJoCo：~1-2ms
  典型总延时：~25-30ms
  最差总延时：~35-40ms
```

结论：

- 50Hz 手指映射对单根手指实时控制足够。
- 典型延时 25-30ms，人类基本感知不到。
- 瓶颈不在 IMU 采集（100Hz），而在串口输出带宽（每颗 IMU 只分到约 18Hz）。
- 如需提高到 100Hz 手指映射，需降低 IMU 单行输出频率或改二进制协议。

### ESP32-S3 升级方案讨论

当前 STM32F103C8T6 的限制：

- Flash 64KB（已用 34KB）
- RAM 20KB（已用 12KB）
- 串口 460800 是文本输出瓶颈
- 扩展到 15 IMU 时引脚和 RAM 不够

ESP32-S3 升级方案：

```text
方案                    带宽         延迟    适合 15 IMU
ESP32-S3 USB CDC       ~12 Mbps     <1ms    最稳
ESP32-S3 Wi-Fi UDP     ~10-20 Mbps  2-5ms   推荐
ESP32-S3 Wi-Fi + 二进制 ~10-20 Mbps  1-3ms   最优
ESP32-S3 BLE           ~200-300kbps 10-30ms 勉强
当前 STM32 串口 460800  ~460 kbps    <1ms    4 IMU 够

推荐：ESP32-S3 + Wi-Fi UDP + 二进制帧
  15 IMU × 100Hz = 1500 帧/秒
  每帧二进制约 30 bytes = 45 KB/s = 360 kbps
  Wi-Fi 实际带宽远超需求
```

ESP32-S3 额外优势：

- 双核 240MHz：一个核跑 SPI 轮询，一个核跑网络
- 512KB SRAM + 外部 PSRAM：15 个 SH2 会话没压力
- 45 个 GPIO：15 路 CS + 15 路 INT 直接接
- 开发阶段先用 USB CDC 有线调试，稳定后切 Wi-Fi
