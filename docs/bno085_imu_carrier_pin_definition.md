# BNO085 IMU 载板 / FPC 引脚定义说明

更新日期：2026-06-02

本文档用于支持硬件工程师绘制 IMUGlove 的 BNO085 IMU 单颗载板、电气转接板、手指 FPC 或“FPC + 刚性小岛”方案。文档中的 BNO085 SIP 行列脚位来自项目早期载板设计资料，正式打样前必须用最终采购的 BNO085 料号和封装图再次核对。

## 1. 当前结论

当前固件使用 BNO085 SPI 多实例方案：

- SPI 模式：`SPI_MODE3`，MSB first。
- 当前 SPI 时钟：`1 MHz`，硬件布线按 `1..3 MHz` 保守可用设计。
- 每颗 IMU 独立 `CS`。
- 每颗 IMU 独立 `INT`，使用 BNO085 `H_INTN` 低有效中断做 data-ready 触发。
- `RST`、`SPI_SCK`、`SPI_MOSI`、`SPI_MISO`、`3V3`、`GND` 为共享总线。

旧文档里的“10 pin 轮询菊花链，不走 INT”方案已经不作为当前 V1 主路线。当前推荐保留 `INT0..INT3`，使用 14 pin 主 FPC 或 8 pin 单岛接口。

## 2. 两种硬件方案

### 方案 A：单个 BNO085 IMU 载板

用途：

- 单颗 BNO085 独立模块。
- 适合台架验证、杜邦线/排针接线、小批量功能确认。
- 每块板只负责 1 颗 BNO085。

建议形态：

- 2 层 FR4。
- 厚度：`0.8 mm` 或 `1.0 mm`，若要贴在手套上可用 `0.6 mm`。
- 尺寸目标：`12 mm x 10 mm` 左右；若需要 2.54 mm 排针，尺寸可放宽。
- 对外接口：8 pin，信号为 `3V3/GND/SPI_SCK/SPI_MOSI/SPI_MISO/RST/CS/INT`。
- 连接器可选：2.54 mm 排针、1.27 mm 排针、8 pin FFC/FPC、焊盘或 castellated 半孔。

优点：

- 最容易画板、焊接、调试。
- 每颗 IMU 可以单独验证。
- 适合先确认 BNO085 封装、SPI 时序、电容和 strap 是否正确。

缺点：

- 穿戴厚度和线束体积较大。
- 多颗 IMU 时需要多组线或额外转接板。
- 不适合最终轻薄手套形态。

### 方案 B：主 FPC + BNO085 刚性小岛

用途：

- 当前 IMUGlove V1 推荐方案。
- 一根手指 FPC 承载 4 路 IMU 总线和弯折几何。
- 每颗 BNO085 放在独立刚性小岛上，再焊接/贴装到主 FPC landing pad。

建议形态：

- 主 FPC：14 pin 近端接口，4 个 8 pad 小岛 landing。
- 小岛 PCB：2 层 FR4，`10.0 mm x 8.0 mm` 目标，`12.0 mm x 8.5 mm` 上限。
- 小岛厚度：`0.6 mm` 优先，`0.8 mm` 可接受。
- 小岛接口：8 pad，所有小岛完全复用同一 PCB。
- 主 FPC 根据位置把小岛通用 `CS/INT` 映射为 `CS0..CS3` 和 `INT0..INT3`。

优点：

- 可穿戴性好，弯折区仍由 FPC 负责。
- BNO085 LGA/SIP 不直接在长 FPC 上扇出，降低标准 FPC 工艺风险。
- 小岛可重复使用，单颗 IMU 载板验证通过后可复用到整指方案。

缺点：

- 需要处理刚柔连接、补强、贴装方向和装配工艺。
- 主 FPC 与刚性小岛要分别做 DFM。
- 对机械定位和应力释放要求更高。

推荐顺序：

1. 先画并打样方案 A 的单个 BNO085 IMU 载板，验证 BNO085 封装、外围和 SPI/INT。
2. 再把同一套 BNO085 局部电路收缩成方案 B 的刚性小岛。
3. 最后把 4 个小岛接入主 FPC。

## 3. BNO085 本体关键引脚连接

以下为每颗 BNO085 必须处理的本体信号。行列脚位来自早期 SIP 载板文档，正式画封装时以最终 datasheet/package drawing 为准。

| BNO085 信号 / 初始脚位 | 方向 | 连接到 | 说明 |
|---|---|---|---|
| `VIN` / `R2C1` | 电源 | `3V3` | BNO085 电源输入，只接 3.3 V。 |
| `GND` / 多个 GND pad | 电源 | `GND` | 所有 GND pad 全部接地，建议铺地。 |
| `COM0/SCK` / `R4C3` | 输入 | `SPI_SCK` | SPI 时钟。 |
| `COM1/MOSI` / `R4C2` | 输入 | `SPI_MOSI` | SPI 主机输出、IMU 输入。 |
| `COM2/MISO` / `R4C1` | 输出 | `MISO_Ux` -> `R_MISO` -> `SPI_MISO` | 每颗 IMU 的 MISO 必须先串电阻再汇入共享 MISO。 |
| `WAKE/CS` / `R5C3` | 输入 | `CS` 或 `CSx` | 片选，低有效。 |
| `HINT` / `R5C1` | 输出 | `INT` 或 `INTx` | 数据就绪中断，低有效。当前固件使用 falling edge。 |
| `RST` / `R3C2` | 输入 | `RST` | 复位，低有效。 |
| `PS0/WAKE` / `R2C4` | 输入 | 上拉到 `3V3` | 协议选择，当前要求为高。 |
| `PS1` / `R2C3` | 输入 | 上拉到 `3V3` | 协议选择，当前要求为高。 |
| `BOOT/BOOTN` / `R3C3` | 输入 | `10 kOhm` 上拉到 `3V3` | 正常启动，避免进入 bootloader。不要接低。 |
| `CAP` / `R1C2` | 输出 | `C_CAP` 到 `GND` | 外接 `0.1 uF`，必须靠近 CAP pad。 |
| `TX` / `R6C2` | 输出 | NC | SPI 模式不用。 |
| `RX` / `R6C3` | 输入 | NC | SPI 模式不用。 |

协议选择：

| `PS0` | `PS1` | 模式 |
|---:|---:|---|
| 0 | 0 | UART |
| 0 | 1 | I2C |
| 1 | 0 | 保留 |
| 1 | 1 | SPI，当前 IMUGlove 使用 |

## 4. 每颗 BNO085 的本地外围

方案 A 和方案 B 的 BNO085 本地电路相同。

| 器件 | 推荐值 | 封装 | 每颗数量 | 连接 | 说明 |
|---|---|---|---:|---|---|
| `U_IMU` | BNO085 SIP | LGA-28，5.2 x 3.8 mm，0.5 mm pitch 候选 | 1 | 本体 | 打样前核对最终封装。 |
| `C_VIN` | `0.1 uF` | 0402 | 1 | `VIN` 到 `GND` | 电源去耦，尽量靠近 VIN，目标 < 3 mm。 |
| `C_BULK` | `1 uF` | 0402 | 1 | `3V3` 到 `GND` | 本地 bulk 电容。 |
| `C_CAP` | `0.1 uF` | 0402 | 1 | `CAP` 到 `GND` | 必须靠近 CAP，目标 < 2 mm。 |
| `R_MISO` | `1 kOhm` | 0402 | 1 | `COM2/MISO` 串到 `SPI_MISO` | 防止未选中 IMU 对共享 MISO 造成泄漏/冲突。 |
| `R_BOOT` | `10 kOhm` | 0402 | 1 | `BOOT/BOOTN` 到 `3V3` | 正常启动上拉。 |
| `R_PS0` | `10 kOhm` 或 `0R` | 0402 | 1 | `PS0` 到 `3V3` | SPI 模式 strap。 |
| `R_PS1` | `10 kOhm` 或 `0R` | 0402 | 1 | `PS1` 到 `3V3` | SPI 模式 strap。 |
| `R_RST_LOCAL` | `10 kOhm`，默认 DNP | 0402 | 0/1 | `RST` 到 `3V3` | 如果近端板已有 RST 上拉，此项不要重复实装太多。 |

建议保留测试点：

- 方案 A：建议放 `TP_3V3`、`TP_GND`、`TP_SCK`、`TP_MOSI`、`TP_MISO`、`TP_CS`、`TP_INT`、`TP_RST`。
- 方案 B：小岛面积有限，至少考虑 `TP_3V3`、`TP_GND`；其余测试点可放在近端接口板。

## 5. 方案 A：单个 IMU 载板接口定义

单个载板对外使用通用 8 pin。若接入 4 路系统，主控或转接板负责给每块板分配不同的 `CSx/INTx`。

| Pin | 信号 | 方向 | 连接到 BNO085 | 说明 |
|---:|---|---|---|---|
| 1 | `3V3` | 电源输入 | `VIN`、本地电容、strap 电阻 | 3.3 V only。 |
| 2 | `GND` | 电源 | 所有 GND、本地电容 | 与主控共地。 |
| 3 | `SPI_SCK` | 主控到 IMU | `COM0/SCK` | 共享 SPI 时钟。 |
| 4 | `SPI_MOSI` | 主控到 IMU | `COM1/MOSI` | 共享 SPI MOSI。 |
| 5 | `SPI_MISO` | IMU 到主控 | `COM2/MISO` 经 `R_MISO` | 共享 SPI MISO。 |
| 6 | `RST` | 主控到 IMU | `RST` | 低有效复位。 |
| 7 | `CS` | 主控到 IMU | `WAKE/CS` | 低有效片选。单板时叫 `CS`，系统中映射为 `CS0..CS3`。 |
| 8 | `INT` | IMU 到主控 | `H_INTN` | 低有效 data-ready。单板时叫 `INT`，系统中映射为 `INT0..INT3`。 |

单个载板接 ESP32-S3 N16R8 的默认测试接法：

| 载板信号 | ESP32-S3 默认 GPIO |
|---|---|
| `3V3` | 外部稳定 3.3 V IMU rail |
| `GND` | `GND` |
| `SPI_SCK` | `GPIO12` |
| `SPI_MOSI` | `GPIO11` |
| `SPI_MISO` | `GPIO13` |
| `RST` | `GPIO18` |
| `CS` | 默认单板测试可用 `GPIO10` |
| `INT` | 默认单板测试可用 `GPIO4` |

单个载板布局要求：

- BNO085 居中或靠近板中心，丝印标清 `X/Y/Z` 或安装方向箭头。
- `C_CAP` 紧贴 `CAP`，`C_VIN` 紧贴 `VIN`。
- `R_MISO` 放在 BNO085 `COM2/MISO` 出口附近，再接到对外 `SPI_MISO`。
- 2 层板建议底层尽量铺地。
- SPI 信号线宽建议 `0.15..0.20 mm` 以上。
- `3V3/GND` 尽量比信号线更宽，建议 `>=0.25 mm`。

## 6. 方案 B：主 FPC + 刚性小岛接口定义

### 6.1 主 FPC 近端 14 pin 定义

这是手指 FPC 到近端主控/转接板的接口。

| Pin | 信号 | 方向 | ESP32-S3 N16R8 | STM32 BluePill | 说明 |
|---:|---|---|---|---|---|
| 1 | `3V3` | 电源 | 外部 3.3 V IMU rail | 3.3 V | 只给 IMU rail，禁止 5 V。 |
| 2 | `GND` | 电源 | `GND` | `GND` | 共地。 |
| 3 | `SPI_SCK` | 主控到 FPC | `GPIO12` | `PA5` | 共享 SPI 时钟。 |
| 4 | `SPI_MOSI` | 主控到 FPC | `GPIO11` | `PA7` | 共享 SPI MOSI。 |
| 5 | `SPI_MISO` | FPC 到主控 | `GPIO13` | `PA6` | 所有小岛经各自 `R_MISO` 汇入。 |
| 6 | `RST` | 主控到 FPC | `GPIO18` | `PA8` | 共享低有效复位。 |
| 7 | `CS0` | 主控到 U0 | `GPIO10` | `PA0` | U0 片选。 |
| 8 | `CS1` | 主控到 U1 | `GPIO9` | `PA1` | U1 片选。 |
| 9 | `CS2` | 主控到 U2 | `GPIO8` | `PA2` | U2 片选。 |
| 10 | `CS3` | 主控到 U3 | `GPIO7` | `PA3` | U3 片选。 |
| 11 | `INT0` | U0 到主控 | `GPIO4` | `PB0` | U0 `H_INTN`。 |
| 12 | `INT1` | U1 到主控 | `GPIO5` | `PB1` | U1 `H_INTN`。 |
| 13 | `INT2` | U2 到主控 | `GPIO6` | `PB10` | U2 `H_INTN`。 |
| 14 | `INT3` | U3 到主控 | `GPIO15` | `PB11` | U3 `H_INTN`。 |

### 6.2 每个刚性小岛 8 pad 定义

小岛 PCB 完全复用，主 FPC 按位置映射 `CS` 和 `INT`。

| 小岛 Pad | 小岛信号 | 方向 | 主 FPC 连接 | 说明 |
|---:|---|---|---|---|
| 1 | `3V3` | 电源 | `3V3` | 3.3 V only。 |
| 2 | `GND` | 电源 | `GND` | 地。 |
| 3 | `SPI_SCK` | 输入 | `SPI_SCK` | 共享 SPI 时钟。 |
| 4 | `SPI_MOSI` | 输入 | `SPI_MOSI` | 共享 SPI MOSI。 |
| 5 | `SPI_MISO` | 输出 | `SPI_MISO` | 小岛本地 `R_MISO` 后输出。 |
| 6 | `RST` | 输入 | `RST` | 共享低有效复位。 |
| 7 | `CS` | 输入 | `CS0..CS3` | 由小岛位置决定。 |
| 8 | `INT` | 输出 | `INT0..INT3` | 由小岛位置决定。 |

位置映射：

| 小岛 | 建议位置 | Pad 7 接 | Pad 8 接 |
|---|---|---|---|
| `U0` | 掌背/近端参考或手指近端参考 | `CS0` | `INT0` |
| `U1` | 近节指段 | `CS1` | `INT1` |
| `U2` | 中节指段 | `CS2` | `INT2` |
| `U3` | 远节指段 | `CS3` | `INT3` |

### 6.3 主 FPC 布局要求

- 主 FPC 承载 14 条近端信号和 4 个 8 pad 小岛 landing。
- 动态弯折区内不要放元件、焊盘、过孔、测试点、铺铜和刚性补强。
- 当前第一版 FPC 工艺目标：`0.10 mm` 线宽 / `0.10 mm` 间距。
- 小岛 landing 区可加局部补强，但补强不得跨越 MCP/PIP/DIP 动态弯折区。
- `SPI_SCK` 尽量短直，附近保持连续地参考。
- `3V3/GND` 在可行处用比信号更宽的线，建议 `>=0.25 mm`。
- 每个小岛丝印或装配层必须标出 `U0..U3` 和 IMU 安装方向。

## 7. 近端接口板要求

无论使用方案 A 还是方案 B，只要接入当前固件，都建议近端接口板满足：

- `CS0..CS3` 各加 `10 kOhm` 上拉到 `3V3`。
- `RST` 加一个有效 `10 kOhm` 上拉到 `3V3`。
- `INT0..INT3` 直连 MCU interrupt-capable GPIO。
- 不在 V1 中使用 GPIO expander 处理 CS/INT。
- 预留测试点：`3V3`、`GND`、`SPI_SCK`、`SPI_MOSI`、`SPI_MISO`、`RST`、`CS0..CS3`、`INT0..INT3`。
- ESP32-S3、IMU rail、电池电源模块、USB-UART、ST-Link 等必须共地。

## 8. 打样前检查清单

- 已锁定最终 BNO085 料号和封装图。
- BNO085 `VIN/GND/CAP/PS0/PS1/BOOT/RST/COM0/COM1/COM2/WAKE-CS/H_INTN` 全部在原理图中处理。
- `PS0=1`、`PS1=1`，进入 SPI 模式。
- `BOOT/BOOTN` 通过 `10 kOhm` 上拉到 `3V3`。
- `CAP` 有 `0.1 uF` 到 GND，且距离 CAP pad 小于 2 mm。
- 每颗 IMU 的 `MISO` 都串 `1 kOhm` 后再接共享 `SPI_MISO`。
- 近端板有 `CS0..CS3` 上拉和一个有效 `RST` 上拉。
- `INT0..INT3` 保留并直连 MCU。
- 没有任何 5 V 进入 IMU/FPC 3.3 V rail。
- 原理图 ERC、PCB/FPC DRC 和厂家 DFM 全部通过后再生成生产文件。
