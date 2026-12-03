# 单指多 IMU 关节角采集验证——设计开发文档

> **2026-05-24 更新**：硬件后续路线已从 10P 无 INT 指节小板转向
> 14P 单指柔性 FPC。固件也从“定时扫四颗”推进到 `INT0..INT3`
> 事件驱动的多实例 SH2/SHTP 服务。新的硬件/协议入口见
> `docs/finger_flex_imu_architecture.md`。

## 1. 背景

### 1.1 项目来源

LuxGlove V1 数采手套（参见 `data_glove_v1_hardware_design.md`）原方案采用 10 路电阻式弯曲传感器 + 1 个手背 IMU。在实际调研中发现，用多个 IMU 分别放在手指各指节上，通过相邻 IMU 的相对姿态差直接计算关节弯曲角度，是一种更直接、精度可能更高的方案。

### 1.2 本阶段目标

在正式设计全手手套之前，先用 **1 根手指 + 4 个 BNO085 IMU** 做最小可行验证，回答以下问题：

1. 4 个 BNO085 能否通过 SPI 稳定挂载在同一块 MCU 上？
2. 每个 IMU 以 100 Hz 输出旋转矢量（四元数），MCU 能否轮询读取？
3. 相邻指节 IMU 的相对四元数能否正确反映 MCP / PIP / DIP 关节角？
4. 串口输出的数据能否被 PC 端接收并可视化？

### 1.3 IMU 放置方案

```text
        末节指骨 (distal phalanx)
        ┌──────┐
        │ IMU3 │ ← DIP 关节
        └──────┘
        中节指骨 (middle phalanx)
        ┌──────┐
        │ IMU2 │ ← PIP 关节
        └──────┘
        近节指骨 (proximal phalanx)
        ┌──────┐
        │ IMU1 │ ← MCP 关节
        └──────┘
        掌骨 (metacarpal)
        ┌──────┐
        │ IMU0 │ ← 手背参考基准
        └──────┘
```

关节角计算方法：

```text
q_MCP = q0⁻¹ × q1    （手背相对于近节指骨）
q_PIP = q1⁻¹ × q2    （近节相对于中节）
q_DIP = q2⁻¹ × q3    （中节相对于末节）

将 q_joint 转换为欧拉角或轴角，提取弯曲分量即为关节角度。
```

## 2. 硬件资源

### 2.1 已有硬件

| 器件 | 数量 | 说明 |
|---|---:|---|
| STM32F103C8T6 开发板（Blue Pill） | 1 | 72 MHz Cortex-M3, 64KB Flash, 20KB RAM |
| BNO085 模块 | 4-5 | 含加速度计 + 陀螺仪 + 磁力计 + 片上融合 |

### 2.2 硬件接线

采用 **SPI 总线 + 独立 CS/INT** 挂载 4 个 BNO085：

```text
STM32F103C8T6          BNO085 × 4
─────────────          ──────────
PA5  (SPI1_SCK)  ────  SCK   (4 路并联)
PA6  (SPI1_MISO) ────  MISO  (4 路并联)
PA7  (SPI1_MOSI) ────  MOSI  (4 路并联)
PA0  (GPIO OUT)  ────  CS0   (手背 IMU0)
PA1  (GPIO OUT)  ────  CS1   (近节 IMU1)
PA2  (GPIO OUT)  ────  CS2   (中节 IMU2)
PA3  (GPIO OUT)  ────  CS3   (末节 IMU3)
PB0  (GPIO IN)   ────  INT0  (手背 IMU0)
PB1  (GPIO IN)   ────  INT1  (近节 IMU1)
PB10 (GPIO IN)   ────  INT2  (中节 IMU2)
PB11 (GPIO IN)   ────  INT3  (末节 IMU3)
PA8  (GPIO OUT)  ────  RST   (共用复位)
3.3V             ────  VIN   (4 路并联)
GND              ────  GND   (4 路并联)
每个 IMU: PS0/WAKE ──> 3.3V, PS1 ──> 3.3V
```

> 注意：BNO085 模块必须将 PS0/WAKE 和 PS1 都接 3.3V 才能进入 SPI 模式。实测中发现 PS0=0V 时模块不响应 SPI 通信。INT 引脚每个 IMU 必须独立接，不能并联。

### 2.3 串口调试输出

```text
PA9  (USART1_TX) ──── USB-TTL RX ──── PC
GND             ──── USB-TTL GND
```

波特率 460800，用于输出四元数和计算后的关节角。

## 3. 软件架构

### 3.1 开发环境

采用 **STM32duino 工具链**（Arduino 框架 + STM32 核心），代码编写和编译烧录分离：

```text
  代码编写                  编译 + 烧录
 ──────────────           ──────────────
 Claude Code / Codex CLI   arduino-cli compile
 Cursor / VS Code          arduino-cli upload
 任意文本编辑器            (或 Arduino IDE GUI)
```

三种工具各司其职，互不冲突：

| 工具 | 用途 | 状态 |
|---|---|---|
| **arduino-cli** | 命令行编译 + 烧录 STM32 | 已安装 |
| **Claude Code / Codex CLI** | AI 辅助写代码、生成固件、调试 | 已安装 |
| Arduino IDE（可选） | GUI 方式编译烧录，作为备用 | 按需安装 |

#### 3.1.1 arduino-cli 配置（已完成）

```bash
# 1. 添加 STM32duino 开发板支持
arduino-cli config add board_manager.additional_urls \
  https://github.com/stm32duino/BoardManagerFiles/raw/main/package_stmicroelectronics_index.json
arduino-cli core update-index

# 2. 安装 STM32 核心
arduino-cli core install STMicroelectronics:stm32

# 3. 验证
arduino-cli board listall | grep -i bluepill
# 应输出：BluePill F103C8
```

#### 3.1.2 依赖库安装

```bash
# 联网安装
arduino-cli lib install "Adafruit BNO08x"

# 或从本地资料目录安装（无需联网）
arduino-cli lib install --zip-path "路径/Adafruit_BNO08x-master.zip"
```

#### 3.1.3 日常开发工作流

```bash
# 项目目录
LuxGlove/
├── finger_imu_firmware/              # Phase 1: 单 IMU 固件
├── finger_imu_dual_firmware/         # Phase 2a: 双 IMU 轮询固件
├── finger_imu_quad_firmware/         # Phase 2b: 四 IMU 轮询固件
├── finger_imu_multi_instance_firmware/ # Phase 2c/3: 多实例实时固件（当前主固件）
├── firmware_backups/                 # 固件备份
├── tools/
│   ├── luxglove_host_app.py          # PyQt 上位机
│   ├── luxglove_imu_protocol.py      # 串口协议解析模块
│   ├── mujoco_single_finger_viewer.py # MuJoCo UDP 查看器
│   └── bno085_serial_viewer.py       # 命令行串口查看器
└── docs/
    └── imu_bringup_debug_log.md      # 调试记录

# 1. 用 Claude Code / Codex CLI 生成或修改代码

# 2. 编译当前主固件
arduino-cli compile \
  --fqbn STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8 \
  finger_imu_multi_instance_firmware/

# 3. 烧录（STLink 方式）
arduino-cli upload \
  --fqbn STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8,upload_method=OpenOCDSTLink \
  finger_imu_multi_instance_firmware/

# 4. 启动 PyQt 上位机
python3 tools/luxglove_host_app.py

# 5. 或用命令行查看器
python3 -u tools/bno085_serial_viewer.py /dev/ttyUSB0
```

#### 3.1.4 FQBN 说明

```text
STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8
  │      │     │          │
  │      │     │          └── 具体板型
  │      │     └── 系列（Generic STM32F1）
  │      └── 架构
  └── 平台（STM32duino）
```

### 3.2 库选择

资料目录中提供了两套 Arduino 库，本验证推荐使用 **Adafruit_BNO08x**：

| 特性 | SparkFun_BNO080 | Adafruit_BNO08x |
|---|---|---|
| 通信接口 | 仅 I2C | I2C / SPI / UART |
| 多 IMU 支持 | 不支持 SPI | 支持 SPI + 独立 CS（本方案必需） |
| SH2 协议栈 | 内嵌精简版 | 完整 sh2/SHTP 实现 |
| 依赖 | 无额外依赖 | Adafruit_BusIO |

**结论：Adafruit_BNO08x 是本验证的唯一选择**，因为只有它支持 SPI 模式，而 4 个 IMU 必须用 SPI。

### 3.3 依赖库安装

已在 3.1.2 节中通过 `arduino-cli lib install` 完成。


### 3.4 程序流程

实际使用的是多实例 SH2/SHTP 固件（`finger_imu_multi_instance_firmware/`），不是直接创建多个 Adafruit_BNO08x 对象。

```text
setup()
  │
  ├─ Serial.begin(460800)
  ├─ SPI.begin()
  ├─ 所有 CS 引脚拉高（PA0/PA1/PA2/PA3）
  │
  ├─ 依次初始化 4 个 BNO085（多实例 SH2/SHTP 会话）
  │   for n in 0..3:
  │     拉低 CS[n]
  │     sh2_open(&hal[n], callback, n)
  │     等待 INT 低电平 → sh2_service()
  │     sh2_setSensorConfig(..., SH2_GAME_ROTATION_VECTOR, 10000us)
  │     拉高 CS[n]
  │
  └─ 四颗 IMU 初始化完成，各自保持独立 SH2 会话

loop()
  │
  ├─ 轮询 4 个 IMU 的 INT 引脚
  │   for n in 0..3:
  │     if INT[n] == LOW:
  │       拉低 CS[n]
  │       sh2_service(instance[n])  // 处理 SHTP 包，触发回调
  │       拉高 CS[n]
  │
  ├─ 每个样本回调中存储 q[n] = {i, j, k, real}
  │
  ├─ 当所有 4 路有新数据后：
  │   │
  │   ├─ 计算 q_MCP = q0⁻¹ × q1
  │   ├─ 计算 q_PIP = q1⁻¹ × q2
  │   ├─ 计算 q_DIP = q2⁻¹ × q3
  │   │
  │   ├─ 转为欧拉角提取关节弯曲角
  │   │
  │   └─ 串口输出：
  │       I,<n>,T,<ms>,Q<n>,<i>,<j>,<k>,<real>,YPR,<y>,<p>,<r>,S,<acc>  // 每颗 IMU
  │       F,T,<ms>,MCP,<deg>,PIP,<deg>,DIP,<deg>,TOTAL,<deg>             // 手指映射
  │
  ├─ 每 5 秒输出统计行：
  │   # stats,ms,<ts>,I0_samples,<n>,I0_max_gap_ms,<ms>,...
  │
  └─ 串口命令处理：c=零位校准, p=暂停, r=重初始化, ?=帮助
```

关键差异（相对于原始 Adafruit 库方案）：

1. 不使用 Adafruit_BNO08x 的 `begin_SPI()` / `getSensorEvent()`，而是直接操作本地 SH2/SHTP 协议栈副本。
2. `shtp.c` 中 `MAX_INSTANCES` 改为 4，每个 IMU 有独立的 SHTP 传输状态。
3. `sh2.c` 增加 `sh2_select(instance)` 切换当前活跃 SH2 会话。
4. 初始化阶段跳过 Product ID 查询，把 INT 低电平窗口留给 `enableReport`。
5. 每颗 IMU 初始化后不再关闭会话，主循环只切 CS 和 `sh2_service()`。

## 4. 参考案例说明

### 4.1 Adafruit_BNO08x 旋转矢量示例

**文件位置：** `ARDUINO/Adafruit_BNO08x-master/examples/rotation_vector/rotation_vector.ino`

**功能：** 读取 1 个 BNO085 的旋转矢量四元数。

**核心 API 调用链：**

```cpp
// 1. 创建实例，参数为 RESET 引脚（-1 表示不使用）
Adafruit_BNO08x bno08x(BNO08X_RESET);

// 2. 初始化——本验证需要改为 SPI 模式
//    原示例用 I2C：
bno08x.begin_I2C();
//    本验证改为 SPI（每个 IMU 独立 CS 和 INT 引脚）：
bno08x.begin_SPI(cs_pin, int_pin);

// 3. 配置输出报告
//    SH2_GAME_ROTATION_VECTOR：不含磁力计的姿态（更适合手指，避免磁场干扰）
//    SH2_ROTATION_VECTOR：含磁力计的绝对姿态（如果需要绝对方向用这个）
bno08x.enableReport(SH2_GAME_ROTATION_VECTOR);  // 默认 10ms = 100Hz

// 4. 循环读取
sh2_SensorValue_t sensorValue;
if (bno08x.getSensorEvent(&sensorValue)) {
    if (sensorValue.sensorId == SH2_GAME_ROTATION_VECTOR) {
        float i = sensorValue.un.gameRotationVector.i;
        float j = sensorValue.un.gameRotationVector.j;
        float k = sensorValue.un.gameRotationVector.k;
        float real = sensorValue.un.gameRotationVector.real;
    }
}

// 5. 检测传感器是否意外复位（SPI 模式下偶尔发生）
if (bno08x.wasReset()) {
    // 重新配置报告
    bno08x.enableReport(SH2_GAME_ROTATION_VECTOR);
}
```

**本验证需要的改造：**

1. `begin_I2C()` → `begin_SPI(cs_pin, int_pin)`，创建 4 个实例。
2. 单实例 → 数组/结构体管理 4 个 IMU。
3. 增加 4 元四元数同步采集 + 关节角计算。
4. 增加串口格式化输出。

### 4.2 SparkFun 库参考（仅 API 参考，不直接使用）

SparkFun 库虽不支持 SPI，但其 API 设计更简洁，可参考以下功能概念：

**文件位置：** `ARDUINO/SparkFun_BNO080_Arduino_Library-master/`

| 示例文件 | 参考价值 | 核心代码 |
|---|---|---|
| `Example1-RotationVector` | 四元数读取的基本流程 | `enableRotationVector(50)` → `dataAvailable()` → `getQuatI/J/K/Real()` |
| `Example2-Accelerometer` | 加速度计读取（如需动态检测可参考） | `enableAccelerometer(50)` → `getAccelX/Y/Z()` |
| `Example3-Gyro` | 陀螺仪读取（如需角速度可参考） | `enableGyro(50)` → `getGyroX/Y/Z()` |
| `Example9-Calibrate` | 动态校准流程 | `calibrateAll()` → ... → `saveCalibration()` |
| `Example11-AdvancedConfig` | 非 I2C 默认地址 / 非 Wire 端口的用法 | `myIMU.begin(0x4A, Wire1)` |

### 4.3 Datasheet 参考

**文件位置：** `BNO080 Datasheet v1.3.pdf`

BNO085 与 BNO080 引脚和协议完全兼容。参考要点：

| 章节 | 内容 | 本验证需要关注的部分 |
|---|---|---|
| Pin Description | 引脚定义 | PS 引脚必须拉高选 SPI 模式 |
| SPI Interface | SPI 时序和协议 | CPOL=0, CPHA=0, 最高 3MHz（验证阶段用 1MHz 即可） |
| SHTP Protocol | 底层通信协议 | 库已封装，一般不需要直接操作 |
| Sensor Reports | 各传感器报告格式 | 旋转矢量报告 ID = 0x05，Game Rotation Vector = 0x08 |
| Reference Schematic | 参考原理图 | `Schematic BNO080.pdf`，用于检查模块外围电路 |

## 5. 关节角算法

### 5.1 四元数基础

BNO085 输出的四元数格式为 `q = real + i·x + j·y + k·z`，满足 `|q| = 1`。

在 Adafruit 库中：

```cpp
sensorValue.un.gameRotationVector.real  // 标量部分 (w)
sensorValue.un.gameRotationVector.i     // 矢量部分 x
sensorValue.un.gameRotationVector.j     // 矢量部分 y
sensorValue.un.gameRotationVector.k     // 矢量部分 z
```

### 5.2 四元数求逆

单位四元数的逆等于其共轭：

```cpp
// q_inv = conjugate(q) for unit quaternion
struct Quaternion {
    float w, x, y, z;
};

Quaternion quatConjugate(Quaternion q) {
    return {q.w, -q.x, -q.y, -q.z};
}
```

### 5.3 四元数乘法

```cpp
Quaternion quatMultiply(Quaternion a, Quaternion b) {
    return {
        a.w*b.w - a.x*b.x - a.y*b.y - a.z*b.z,  // w
        a.w*b.x + a.x*b.w + a.y*b.z - a.z*b.y,  // x
        a.w*b.y - a.x*b.z + a.y*b.w + a.z*b.x,  // y
        a.w*b.z + a.x*b.y - a.y*b.x + a.z*b.w   // z
    };
}
```

### 5.4 关节角提取

```cpp
// 相对姿态四元数
Quaternion q_mcp = quatMultiply(quatConjugate(q0), q1);
Quaternion q_pip = quatMultiply(quatConjugate(q1), q2);
Quaternion q_dip = quatMultiply(quatConjugate(q2), q3);

// 从四元数提取弯曲角（绕手指关节轴的旋转）
// 假设弯曲轴为 X 轴（取决于 IMU 安装方向），提取 pitch 分量：
float bendAngle(Quaternion q) {
    // 方法1：欧拉角提取 pitch
    // pitch = asin(2*(q.w*q.x - q.y*q.z))  -- 可能需要调整轴

    // 方法2：轴角转换，取主旋转角
    float angle = 2.0 * acos(q.w);  // 总旋转角（弧度）
    return angle * 180.0 / PI;       // 转为角度
}
```

> 注意：具体哪个轴对应"弯曲"取决于 IMU 安装方向，需要在标定时确定。初始标定方法：手指伸直时记录 q0-q3 作为零位，后续角度为相对零位的偏移。

### 5.5 标定体系

本方案有三层标定，必须按顺序完成：

#### 第一层：BNO085 芯片级动态校准

BNO085 出厂有基本校准，但每次上电后陀螺零偏可能漂移，磁力计受环境干扰。需要做动态校准让片上融合算法输出稳定的四元数。

**触发方式（参考 SparkFun Example9-Calibrate）：**

```cpp
// 1. 开启动态校准（加速度计 + 陀螺仪 + 磁力计）
imu.calibrateAll();

// 2. 使能 Game Rotation Vector（本方案不用磁力计，只用 accel+gyro）
imu.enableGameRotationVector(10);  // 10ms = 100Hz

// 3. 让用户执行校准动作：
//    - 将手平放在桌面上静止 2-3 秒 → 加速度计校准
//    - 保持静止 2-3 秒 → 陀螺仪零偏校准
//    - （Game Rotation Vector 不用磁力计，无需 8 字形旋转）

// 4. 等待精度等级达到 High (3)
if (imu.getQuatAccuracy() == 3) {
    // 5. 保存 DCD（Dynamic Calibration Data）到 Flash
    imu.saveCalibration();
    imu.endCalibration();
}
```

**本方案简化：Game Rotation Vector 不依赖磁力计，所以只需要加速度计 + 陀螺仪校准。操作就是"上电后手平放桌面静止几秒"，校准数据由 BNO085 自动保存。**

#### 第二层：安装零点标定

IMU 贴到手指上之后，每次佩戴"伸直"状态的四元数都不一样。需要记录一个零位基准。

```cpp
// 手指完全伸直、自然平放时，按标定键或收到串口 'c' 命令
Quaternion q_zero[4];  // 4 个 IMU 的零位四元数

void calibrateZeroPoint() {
    // 采集当前帧所有 IMU 的四元数作为零位
    for (int n = 0; n < 4; n++) {
        q_zero[n] = current_q[n];
    }
}

// 实际使用时：先去零位偏移，再算关节角
// q_joint = q_zero_parent⁻¹ × q_zero_child⁻¹ × q_child × ... 不对
// 正确做法：
Quaternion q_palm_calibrated  = quatMultiply(quatConjugate(q_zero[0]), current_q[0]);
Quaternion q_prox_calibrated  = quatMultiply(quatConjugate(q_zero[0]), current_q[1]);
Quaternion q_mid_calibrated   = quatMultiply(quatConjugate(q_zero[0]), current_q[2]);
Quaternion q_dist_calibrated  = quatMultiply(quatConjugate(q_zero[0]), current_q[3]);

// 然后正常计算关节角
Quaternion q_mcp = quatMultiply(quatConjugate(q_palm_calibrated), q_prox_calibrated);
// ...（此时伸直状态三关节角应为 0）
```

#### 第三层：轴映射标定

IMU 的 X/Y/Z 轴和手指的弯曲/侧偏/旋转轴不一定对齐。需要在第二层完成后做一次轴映射确认。

**方法：分别做单自由度运动，观察四元数变化**

```text
标定步骤（以食指为例）：
1. 零点标定完成，关节角归零。
2. 只弯曲 MCP 关节（握拳动作），观察 q_mcp 的四元数分量：
   - 哪个轴变化最大 → 记录为"弯曲轴"（通常是 pitch，对应 i 或 j 分量）
3. 只做侧偏（手指左右摆），观察 q_mcp 的四元数分量：
   - 哪个轴变化最大 → 记录为"侧偏轴"
4. 记录轴映射表，在 bendAngle() 函数中固定使用正确的轴。
```

**如果 IMU 安装方向统一（所有模块朝向一致），只需标定一次。如果模块安装方向不一致，每个 IMU 需要单独的轴映射矩阵。**

#### 完整标定流程时序

```text
上电
  │
  ▼
第一层：手平放桌面静止 3 秒 → BNO085 自动完成 accel+gyro 校准
  │  （accuracy 到达 3 = High）
  ▼
第二层：手指自然伸直，发送 'c' 命令 → 记录 4 路零位四元数
  │
  ▼
第三层（首次使用或重新安装后）：依次做弯曲、侧偏动作
  │  → 确认轴映射
  ▼
正常采集，输出关节角
```

#### 标定数据持久化

零位四元数和轴映射参数应保存到 STM32 Flash 或通过串口传给 PC 保存为 JSON profile。下次上电时直接加载，不需要每次都重新标定第二层和第三层。

```json
{
  "calibration_version": 1,
  "date": "2025-05-14",
  "imu_count": 4,
  "zero_quaternions": [
    {"w": 0.999, "x": 0.001, "y": 0.002, "z": 0.000},
    {"w": 0.998, "x": 0.003, "y": 0.015, "z": 0.001},
    {"w": 0.997, "x": 0.005, "y": 0.025, "z": 0.002},
    {"w": 0.995, "x": 0.008, "y": 0.040, "z": 0.003}
  ],
  "axis_mapping": {
    "bend_axis": "x",
    "spread_axis": "z",
    "comment": "all IMUs oriented consistently, bend = quat x component"
  },
  "leaphand_joint_offset": {
    "mcp_zero_offset_deg": 90.0,
    "pip_zero_offset_deg": 270.0,
    "dip_zero_offset_deg": 90.0,
    "comment": "matched to DOGlove udp_receiver.py format"
  }
}
```

## 6. 串口输出协议

波特率 460800。

### 6.1 数据格式

三种输出行，逗号分隔，换行结尾：

**IMU 四元数行**（每颗约 20 Hz 输出）：

```text
I,<imu_id>,T,<timestamp_ms>,Q<imu_id>,<i>,<j>,<k>,<real>,YPR,<yaw>,<pitch>,<roll>,S,<accuracy>
```

**手指关节映射行**（约 50 Hz 输出）：

```text
F,T,<timestamp_ms>,MCP,<mcp_deg>,PIP,<pip_deg>,DIP,<dip_deg>,TOTAL,<total_deg>
```

**统计行**（每 5 秒一次）：

```text
# stats,ms,<timestamp>,I0_samples,<n>,I0_max_gap_ms,<ms>,I1_samples,<n>,I1_max_gap_ms,<ms>,...
```

### 6.2 控制命令

PC → MCU 通过串口发送单字节命令：

| 命令 | 功能 |
|---|---|
| `c` | 触发零点标定（记录当前姿态为零位） |
| `p` | 暂停/继续数据输出 |
| `r` | 重置所有 IMU 并重新初始化 |
| `?` | 查询固件支持的命令帮助 |

## 7. 验证步骤

### Phase 1：单 IMU 通信验证 ✅ 已完成

1. 只接 1 个 BNO085，用 SPI 模式连线。
2. 烧录 `finger_imu_firmware/finger_imu_firmware.ino`。
3. 确认串口能稳定输出四元数。
4. 旋转模块，观察四元数是否正确变化。

实际接线：

```text
STM32F103C8T6        BNO085
PA5 SPI1_SCK  ────  SCK
PA6 SPI1_MISO ────  MISO
PA7 SPI1_MOSI ────  MOSI
PA0 GPIO OUT  ────  CS
PB0 GPIO IN   ────  INT / HINT
PA8 GPIO OUT  ────  RST
3.3V          ────  VIN / 3V3
GND           ────  GND
PS0/WAKE      ────  3.3V  （必须，否则模块不进 SPI 模式）
PS1           ────  3.3V
```

关键发现：
- BNO085 的 PS0/WAKE 和 PS1 必须都接 3.3V，否则模块不会响应 SPI 通信。实测 PS0=0V 时固件报 `ERR,bno085_not_found`。
- INT/HINT 引脚必须接，Adafruit BNO08x 库依赖它判断数据就绪。

编译和烧录：

```bash
arduino-cli compile \
  --fqbn STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8 \
  finger_imu_firmware/

arduino-cli upload \
  --fqbn STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8,upload_method=OpenOCDSTLink \
  finger_imu_firmware/
```

串口查看：

```bash
python3 tools/bno085_serial_viewer.py /dev/ttyUSB0 --baud 115200
```

阶段通过标准（已全部满足）：

- 上电后串口出现 `# bno085_found`。
- 静止时四元数数值稳定，`YPR` 抖动小于 1-2 度。
- 发送 `c` 后当前姿态附近的 `YPR` 回到接近 0。
- 转动模块时 yaw/pitch/roll 至少有一个轴连续变化，无 `ERR,bno085_not_found`。

### Phase 2：4 IMU 同时读取 ✅ 已完成

1. 接上全部 4 个 BNO085，分配独立 CS0-CS3 和 INT0-INT3。
2. 使用多实例 SH2/SHTP 固件读取 4 个 IMU。
3. 确认 4 路四元数独立更新，无冲突。

实际开发经历了三个阶段：

**阶段 2a：4 IMU 轮询扫描**（`finger_imu_quad_firmware/`）

使用 Adafruit_BNO08x 库的 `sh2_close()` / `begin_SPI()` 轮询方式，每次切换 IMU 时重新初始化。四颗都能读到，但每颗 IMU 更新间隔约 7 秒，不适合实时控制。

**阶段 2b：IMU1 漏接排查**

初次四路扫描时 IMU1 一直报 `bno085_not_found`，经排查发现是 IMU1 的 CS 和 INT 线漏接。补接后四颗全部通过。

**阶段 2c：多实例 SH2/SHTP 固件**（`finger_imu_multi_instance_firmware/`）

改造方案：
- 从 `BNO080 BNO085资料/ARDUINO/Adafruit_BNO08x-master/src/` 复制 SH2/SHTP 源码到固件目录
- `shtp.c`：`MAX_INSTANCES` 从 1 改为 4，每颗 IMU 独立 SHTP 传输状态
- `sh2.c`：增加 `sh2_select(instance)` 切换当前 SH2 会话
- 初始化阶段跳过 Product ID 查询，把 INT 低电平窗口留给 `enableReport`
- 主循环只切 CS 和 `sh2_service()`，不重新初始化

实测结果：
- 四颗 IMU 各自保持独立 SH2 会话
- 每颗内部服务约 100 samples/s
- 串口输出每颗约 20 Hz，手指映射约 50 Hz
- 编译结果：Flash 34,404 bytes (52%), RAM 12,616 bytes (61%)

关键调试发现：
- Adafruit BNO08x 库内部把 `spi_dev`、`_int_pin`、`_reset_pin`、`_sensor_value` 定义为全局 `static`，不能直接多实例
- `sh2.c` 只有一个全局 `_sh2` 会话，`shtp.c` 的 `MAX_INSTANCES` 为 1
- 轮询版本（`sh2_close()` + `begin_SPI()`）可行但每颗更新间隔约 7 秒
- 多实例版本初始化时如果先查询 Product ID 会消耗掉 INT 低电平窗口，导致 `enableReport` 无法进入设备

编译和烧录：

```bash
arduino-cli compile \
  --fqbn STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8 \
  finger_imu_multi_instance_firmware/

arduino-cli upload \
  --fqbn STMicroelectronics:stm32:GenF1:pnum=BLUEPILL_F103C8,upload_method=OpenOCDSTLink \
  finger_imu_multi_instance_firmware/
```

### Phase 3：关节角计算 ✅ 已完成

1. 用胶带/魔术贴将 4 个 IMU 固定在手指各指节上。
2. 手指伸直，触发零点标定（串口发送 `c`）。
3. 固件实时计算 MCP / PIP / DIP 关节角并输出 `F,...` 行。
4. 串口波特率已从 115200 升至 460800。

实际算法：

```text
q_MCP = q0⁻¹ × q1    （手背相对于近节指骨）
q_PIP = q1⁻¹ × q2    （近节相对于中节）
q_DIP = q2⁻¹ × q3    （中节相对于末节）
```

输出格式：

```text
F,T,<ms>,MCP,<deg>,PIP,<deg>,DIP,<deg>,TOTAL,<deg>
```

待确认：当前使用 `pitch` 作为弯曲角，具体哪个轴对应"弯曲"取决于 IMU 安装方向，需要标定时确定。

### Phase 4：MuJoCo LeapHand 单指实时控制 🔧 PyQt 上位机已就绪

PyQt 上位机已开发完成（`tools/luxglove_host_app.py`），提供以下功能：

- 串口连接/断开、刷新端口列表，默认波特率 460800
- 发送固件命令：`c`=伸直校准, `p`=暂停/继续, `r`=重初始化, `?`=命令帮助
- 显示 IMU0-IMU3 在线状态、样本率、最大间隔、YPR
- 显示 MCP/PIP/DIP/TOTAL 角度和 2D 手指骨架模拟
- 从界面选择 MuJoCo XML 并启动模型查看器
- 通过 UDP 127.0.0.1:5010 发送手指角度给 MuJoCo

启动上位机：

```bash
python3 tools/luxglove_host_app.py
```

依赖安装：

```bash
python3 -m pip install --user -r requirements-host.txt
```

这是整个验证的最终目标——用 4 个 IMU 采集的手指关节角，实时驱动 MuJoCo 中 LeapHand 模型的对应手指，实现"手指弯曲 → 虚拟手同步弯曲"的闭环。

#### 4.1 DOGlove 现有架构（可直接复用）

DOGlove 项目（`/home/luxsan_aard/Documents/DoGlove/DOGlove/`）已经实现了完整的手套 → MuJoCo 数据链路，并包含 LeapHand 模型。架构如下：

```text
DOGlove 原始链路（弯曲传感器 + 编码器）：
手套 MCU (UART)
  │ 921600 baud, 0xAA55 帧头, 76 字节/帧, 16 路关节角
  ▼
glove_mcu.py (UARTReader)
  │ 解析帧 → 计算关节角 → UDP 发送
  ▼
udp_receiver.py (UDPReceiver)
  │ UDP 127.0.0.1:5009 接收 → URDF 关节角转换 (zero_offset + sign)
  ▼
fk.py (直接 FK) 或 fk_ik_core.py (FK → 指尖位置 → IK → 目标手)
  │ data.ctrl[joint_id] = angle_rad
  ▼
MuJoCo 渲染 (DOGlove FK 手套 + LeapHand IK 目标手)
```

本验证需要替换链路的前端（UART 读取 + 关节角计算），复用后端（MuJoCo + LeapHand 模型）。

#### 4.2 LeapHand 模型（DOGlove 内已包含）

LeapHand MuJoCo 模型文件位置：

```text
/home/luxsan_aard/Documents/DoGlove/DOGlove/hand_meshes/leap_hand/
├── scene.xml          ← 场景入口（含 mocap target body 用于 IK）
├── right_hand.xml     ← LeapHand 16-DOF 模型定义
├── robot.urdf         ← URDF 版本
└── meshes/            ← STL 网格文件
```

LeapHand 的关节编号（数字命名，来自 `right_hand.xml`）：

```text
食指 (index)：           中指 (middle)：          无名指 (ring)：           拇指 (thumb)：
  joint 1 → MCP 弯曲      joint 5 → MCP 弯曲       joint 9  → MCP 弯曲      joint 12 → 近节弯曲
  joint 0 → PIP 弯曲      joint 4 → PIP 侧摆       joint 8  → PIP 侧摆      joint 13 → 中节微调
  joint 2 → DIP 弯曲      joint 6 → DIP 弯曲       joint 10 → DIP 弯曲      joint 14 → 远节弯曲
  joint 3 → 指尖弯曲      joint 7 → 指尖弯曲       joint 11 → 指尖弯曲      joint 15 → 拇指尖

每指 4 个关节，共 16 个。关节范围（弧度）：
  MCP: [-0.314, 2.23]
  PIP: [-0.5, 0.15] 或 [-1.047, 1.047]（侧摆）
  DIP: [-0.506, 1.885]
  指尖: [-0.366, 2.042]
```

本验证只控制 **1 根手指（如食指 joint 1/0/2/3）**，其余关节保持零位。

#### 4.3 两种接入方式

**方式 A：直接串口 → MuJoCo FK（简单，验证阶段推荐）**

跳过 DOGlove 的 UDP 链路，Python 脚本直接读串口并驱动 LeapHand：

```text
4× BNO085 → SPI → STM32 → 串口(115200) → Python(PySerial) → MuJoCo LeapHand
```

```python
# imu_leap_finger.py — 直接串口驱动 LeapHand 单指
import mujoco, mujoco.viewer, serial, math, time

LEAP_XML = "/home/luxsan_aard/Documents/DoGlove/DOGlove/hand_meshes/leap_hand/scene.xml"
model = mujoco.MjModel.from_xml_path(LEAP_XML)
data = mujoco.MjData(model)

# LeapHand 食指关节名 → joint ID 映射
JOINT_MCP = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, "1")  # MCP bend
JOINT_PIP = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, "0")  # PIP bend
JOINT_DIP = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, "2")  # DIP bend
JOINT_TIP = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, "3")  # fingertip

# ctrl 索引与 joint 索引对应（actuator name 就是 joint name）
# actuator 顺序: "1","0","2","3" (食指4个) + "5","4","6","7" (中指4个) + ...
CTRL_MCP = 0  # actuator "1"
CTRL_PIP = 1  # actuator "0"
CTRL_DIP = 2  # actuator "2"
CTRL_TIP = 3  # actuator "3"

ser = serial.Serial("/dev/ttyUSB0", 115200, timeout=0.01)

def parse_line(line):
    """解析: T,<ts>,Q0,...,A,<mcp>,<pip>,<dip>"""
    parts = line.strip().split(",")
    a_idx = parts.index("A")
    return (float(parts[a_idx+1]), float(parts[a_idx+2]), float(parts[a_idx+3]))

with mujoco.viewer.launch_passive(model, data) as viewer:
    while viewer.is_running():
        try:
            line = ser.readline().decode("utf-8")
            if line.startswith("T"):
                mcp, pip, dip = parse_line(line)
                data.ctrl[CTRL_MCP] = math.radians(mcp)
                data.ctrl[CTRL_PIP] = math.radians(pip)
                data.ctrl[CTRL_DIP] = math.radians(dip)
                # 指尖关节跟随 DIP 联动（人手 DIP 和指尖近乎 1:1）
                data.ctrl[CTRL_TIP] = math.radians(dip * 0.8)
        except: pass
        mujoco.mj_step(model, data)
        viewer.sync()
```

**方式 B：替换 DOGlove 前端，复用完整 FK→IK 链路（扩展阶段使用）**

保留 DOGlove 的 UDP 架构，写一个新的 IMU 前端脚本替代 `glove_mcu.py`：

```text
IMU STM32 → 串口 → imu_to_udp.py → UDP:5009 → udp_receiver.py → fk_ik_core.py --model leaphand
```

`imu_to_udp.py` 需要做的：
1. 读串口解析 IMU 四元数
2. 计算 16 路关节角（本验证只有 3-4 路非零，其余填零）
3. 按 DOGlove 的 `zero_offset + sign` 做关节角转换（参考 `udp_receiver.py` 的 `_JOINT_TO_URDF_TRANSFORMS`）
4. 通过 UDP 发送 16 个 float（struct.pack 4×16 bytes）

```python
# imu_to_udp.py — IMU 数据转 DOGlove UDP 格式
import serial, struct, socket, math

udp_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
UDP_ADDR = ("127.0.0.1", 5009)  # DOGlove 关节端口

# DOGlove 的关节角转换参数（来自 udp_receiver.py）
# (source_index, zero_offset_deg, sign)
JOINT_TRANSFORMS = (
    (0, 90.0, -1), (1, 270.0, 1), (2, 180.0, 1), ...  # 16组
)

ser = serial.Serial("/dev/ttyUSB0", 115200, timeout=0.01)

while True:
    line = ser.readline().decode("utf-8")
    if not line.startswith("T"): continue

    # 解析 3 个关节角
    mcp, pip, dip = parse_line(line)  # 从 IMU 四元数计算

    # 填充 16 路关节数据，只有食指有值
    raw_angles = [90.0] * 16  # 默认零位
    raw_angles[0] = mcp  # source_index 0 → index MCP
    raw_angles[1] = pip  # source_index 1 → index PIP
    # ... 按实际映射填入

    # URDF 转换
    urdf_radians = []
    for source_idx, zero_offset, sign in JOINT_TRANSFORMS:
        urdf_radians.append(math.radians(sign * (raw_angles[source_idx] - zero_offset)))

    # UDP 发送
    udp_sock.sendto(struct.pack("f" * 16, *urdf_radians), UDP_ADDR)
```

#### 4.4 DOGlove 关节角映射参考

DOGlove 在 `udp_receiver.py` 中定义了手套 16 路关节到 URDF 的转换，每组为 `(source_index, zero_offset_deg, sign)`：

```python
# DOGlove 的原始映射（来自 udp_receiver.py 第 15-32 行）
_JOINT_TO_URDF_TRANSFORMS = (
    (0,  90.0, -1),   # thumb_dip
    (1, 270.0,  1),   # thumb_pip
    (2, 180.0,  1),   # thumb_mcp_s
    (3, 270.0,  1),   # thumb_mcp_r
    (4,  90.0, -1),   # index_dip
    (5, 270.0,  1),   # index_pip
    (6, 180.0, -1),   # index_mcp_s
    (7,  90.0, -1),   # middle_dip
    (8, 270.0,  1),   # middle_pip
    (9, 180.0, -1),   # middle_mcp_s
    (10, 90.0, -1),   # ring_dip
    (11,270.0,  1),   # ring_pip
    (12,180.0, -1),   # ring_mcp_s
    (13, 90.0, -1),   # little_dip
    (14,270.0,  1),   # little_pip
    (15,180.0, -1),   # little_mcp_s
)
```

本验证的 IMU 方案与 DOGlove 弯曲传感器方案不同，关节角含义和零位不一样，需要重新标定 `zero_offset` 和 `sign`。但 DOGlove 的框架（UDP 接收 → URDF 转换 → MuJoCo 控制）可以直接复用。

#### 4.5 DOGlove FK/IK 双手渲染架构

DOGlove 的 `fk_ik_core.py` 支持双手渲染：左手套 FK（DOGlove-v3.xml）+ 右手 IK（目标手如 LeapHand）。通过 `--model leaphand` 参数选择目标手。本验证可以简化为只渲染 LeapHand（方式 A），也可以复用完整 FK→IK 架构（方式 B）。

#### 4.6 验证检查项

| 检查项 | 通过标准 |
|---|---|
| 串口数据稳定接收 | 无乱码，无丢包超过 5% |
| 伸直时虚拟手指伸直 | 三关节角接近 0° |
| 弯曲时虚拟手指跟随弯曲 | 角度变化平滑，延迟 < 100ms |
| 快速屈伸响应 | 虚拟手指无明显滞后或抖动 |
| 零点标定有效 | 每次标定后伸直姿态对应 0° |
| LeapHand 关节不超限 | ctrl 值在 `ctrlrange` 范围内 |

## 8. 已知风险与应对

| 风险 | 影响 | 应对 |
|---|---|---|
| BNO085 PS 引脚未接 3.3V | 模块不进入 SPI 模式，报 `bno085_not_found` | PS0/WAKE 和 PS1 都必须接 3.3V |
| BNO085 SPI 模式不稳定 | 数据丢包或 IMU 需频繁复位 | 降低 SPI 时钟到 1MHz；检查接线长度和电平 |
| IMU 采样不同步 | 4 路四元数有时间差，关节角抖动 | 记录每路时间戳，PC 端做插值对齐 |
| IMU 安装方向不一致 | 关节角轴映射混乱 | 统一模块安装朝向，在标定中补偿旋转矩阵 |
| SPI 总线 MISO 冲突 | 数据乱码 | 确认 BNO085 模块 MISO 在 CS 未选中时为高阻态；所有 CS 上电先拉高 |
| STM32F103 Flash 不足 | 编译失败 | 多实例固件约 34KB Flash / 12KB RAM，F103C8T6 可用 |
| Adafruit_BNO08x 库单实例限制 | 不能直接创建 4 个 BNO08x 对象 | 使用本地 SH2/SHTP 多实例驱动 |
| 手指运动时线缆干扰 | IMU 位置偏移导致角度跳变 | 用柔软短线固定，验证阶段允许一定误差 |
| IMU 偶发初始化失败 | 上电时某颗 IMU 的 INT 窗口未命中，后续无数据 | `r` 命令重初始化或复位 STM32；后续固件加自动重试逻辑 |

## 9. 后续扩展方向

验证通过后，本方案可向以下方向扩展：

- **全手 IMU 方案**：每根手指 3 个 IMU + 手背 1 个 = 16 个 IMU，控制 LeapHand 全部 16 个关节，需要更大 Flash 的 MCU（STM32G474 或 ESP32-S3）。
- **IMU + 弯曲传感器混合方案**：主要关节用 IMU，次要关节用弯曲传感器，减少 IMU 数量。
- **无线化**：ESP32-S3 + Wi-Fi UDP + 二进制帧，实时传输到 PC。BLE 带宽不足以支撑 15 IMU。
- **Sim-to-Real**：用 LeapHand 物理手执行 IMU 手套采集到的动作，实现遥操作。
- **ROS2 集成**：通过 ROS2 topic 发布关节数据，对接更复杂的机器人控制栈。

### 9.1 ESP32-S3 全手升级方案

| 方案 | 带宽 | 延时 | 适合 15 IMU |
|---|---:|---|---|
| ESP32-S3 USB CDC（有线） | ~12 Mbps | <1ms | 最稳 |
| ESP32-S3 Wi-Fi UDP + 二进制帧 | ~10-20 Mbps | 1-3ms | 推荐 |
| ESP32-S3 BLE | ~200-300 kbps | 10-30ms | 勉强 |
| 当前 STM32 串口 460800 | ~460 kbps | <1ms | 4 IMU 够用 |

推荐组合：ESP32-S3 + Wi-Fi UDP + 二进制帧。

```text
ESP32-S3 固件：
  15× BNO085 SPI 多实例 → 计算关节角 → 打包成二进制帧
  → Wi-Fi UDP 发到 PC

实际能力：
  15 IMU × 100Hz = 1500 帧/秒
  每帧二进制约 30 bytes = 45 KB/s = 360 kbps
  Wi-Fi 实际带宽 10+ Mbps，远超需求
```

ESP32-S3 额外优势：

- 双核 240MHz：一个核跑 SPI 轮询，一个核跑网络和串口
- 512KB SRAM + 外部 PSRAM：15 个 SH2 会话没压力
- 45 个 GPIO：15 路 CS + 15 路 INT 直接接
- 开发阶段先用 USB CDC 有线调试，稳定后切 Wi-Fi

### 9.2 当前 STM32 方案延时评估

实测条件：4 颗 BNO085，多实例固件，串口 460800，18 秒采样。

```text
IMU 内部采样：每颗 100 Hz
IMU 串口输出：每颗约 18-19 Hz（被手指映射和统计行分流）
手指映射输出：49.8 Hz，间隔 p50=20ms p95=22ms max=28.6ms
端到端延时：典型 25-30ms，最差 35-40ms
```

结论：50Hz 手指映射 + 25-30ms 延时对单根手指实时控制足够。瓶颈在串口文本输出带宽，不在 IMU 采集。升级到 ESP32-S3 + 二进制协议后可将手指映射提升到 100Hz。

## 10. 文件索引

### 10.0 项目固件和工具

```text
LuxGlove/
├── finger_imu_firmware/              # Phase 1: 单 IMU 固件（115200）
│   └── finger_imu_firmware.ino
├── finger_imu_dual_firmware/         # Phase 2a: 双 IMU 轮询固件
│   └── finger_imu_dual_firmware.ino
├── finger_imu_quad_firmware/         # Phase 2b: 四 IMU 轮询固件
│   └── finger_imu_quad_firmware.ino
├── finger_imu_multi_instance_firmware/ # Phase 2c/3: 多实例实时固件（460800）
│   ├── finger_imu_multi_instance_firmware.ino
│   ├── LuxBNO08xMulti.h              # 多实例 BNO085 封装
│   ├── sh2.c/h                        # 本地 SH2 协议栈（4 实例）
│   ├── shtp.c/h                       # 本地 SHTP 传输协议（4 实例）
│   ├── sh2_SensorValue.c/h
│   ├── sh2_hal.h
│   ├── sh2_err.h
│   └── sh2_util.c/h
├── firmware_backups/                  # 各阶段固件备份
│   ├── finger_imu_firmware_single_imu_2026-05-19.ino
│   ├── finger_imu_firmware_single_imu_hold_extra_cs_2026-05-19.ino
│   └── finger_imu_firmware_single_imu1_probe_2026-05-19.ino
├── tools/
│   ├── luxglove_host_app.py           # ★ PyQt 上位机（串口+IMU+MuJoCo）
│   ├── luxglove_imu_protocol.py       # ★ 串口协议解析模块
│   ├── mujoco_single_finger_viewer.py # MuJoCo 单指 UDP 查看器
│   └── bno085_serial_viewer.py        # 命令行串口查看器
├── docs/
│   └── imu_bringup_debug_log.md       # ★ 调试过程完整记录
└── requirements-host.txt              # 上位机 Python 依赖
```

### 10.1 BNO085 资料

```
BNO080 BNO085资料/
├── BNO080 Datasheet v1.3.pdf              ← 芯片数据手册（BNO085 兼容）
├── Schematic BNO080.pdf                    ← 参考原理图
└── ARDUINO/
    ├── Adafruit_BNO08x-master/             ← ★ 本验证使用此库
    │   ├── src/
    │   │   ├── Adafruit_BNO08x.cpp/h       ← 主驱动（支持 SPI）
    │   │   ├── sh2.c/h                     ← SH2 协议栈
    │   │   ├── sh2_SensorValue.c/h         ← 传感器值解析
    │   │   └── shtp.c/h                    ← SHTP 传输协议
    │   └── examples/
    │       ├── rotation_vector/             ← ★ 核心参考：四元数读取
    │       ├── quaternion_yaw_pitch_roll/   ← 欧拉角转换参考
    │       └── more_reports/                ← 多传感器报告参考
    └── SparkFun_BNO080_Arduino_Library-master/  ← 仅 API 概念参考
        ├── src/
        │   └── SparkFun_BNO080_Arduino_Library.cpp/h
        └── examples/
            ├── Example1-RotationVector/     ← 四元数读取概念参考
            ├── Example9-Calibrate/          ← 校准流程概念参考
            └── Example11-AdvancedConfig/    ← 多地址/多端口概念参考
```

### 10.2 DOGlove 参考（LeapHand 模型 + MuJoCo 控制链路）

```
/home/luxsan_aard/Documents/DoGlove/DOGlove/
├── fk.py                                   ← ★ 简单 FK 可视化（方式 A 参考）
├── fk_ik_core.py                           ← FK→IK 双手渲染（方式 B 参考）
├── glove_mcu.py                            ← UART 读取 + UDP 发送（链路参考）
├── udp_receiver.py                         ← UDP 接收 + URDF 关节角转换（核心参考）
├── servo.py                                ← 舵机读取（不需要，但可参考 UDP 发送格式）
├── uart_reader_base.py                     ← UART 基类（参考线程管理）
├── hand_meshes/
│   └── leap_hand/                          ← ★ LeapHand MuJoCo 模型
│       ├── scene.xml                       ←   场景入口（含 mocap target）
│       ├── right_hand.xml                  ←   16-DOF 手模型定义
│       └── meshes/                         ←   STL 网格文件
└── DOGlove_meshes/
    └── DOGlove-v3.xml                      ← DOGlove 手套 FK 模型（方式 B 需要）
```
