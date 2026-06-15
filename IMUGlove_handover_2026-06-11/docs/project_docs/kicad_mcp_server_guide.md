# KiCAD MCP Server AI 使用指南

## 概述

KiCAD MCP Server (v2.1.0-alpha) 是一个通过 STDIO JSON 协议与 KiCAD 9.0 Python API (pcbnew) 交互的服务，允许 AI 直接创建和编辑 KiCAD PCB 项目。

**安装路径：** `/tmp/KiCAD-MCP-Server/`
**Python 接口脚本：** `/tmp/KiCAD-MCP-Server/python/kicad_interface.py`

## 1. 通信协议

### 1.1 调用方式

Python 子进程通过 stdin 接收 JSON 命令，通过 stdout 返回 JSON 响应。**每次启动进程只能处理一条命令**（非持久会话）。

```bash
echo '<JSON命令>' | PYTHONPATH="" python3 /tmp/KiCAD-MCP-Server/python/kicad_interface.py
```

### 1.2 两种输入格式

#### 格式 A：自定义格式（推荐，更简单）

```json
{
  "command": "<命令名>",
  "params": {
    "<参数1>": "<值1>",
    "<参数2>": "<值2>"
  }
}
```

**注意：** 参数必须放在 `params` 对象内，不是放在根级。例如：

```bash
# 正确 ✓
echo '{"command":"create_project","params":{"name":"my_board","path":"/path/to/dir"}}' | ...

# 错误 ✗（name 会被忽略，使用默认值 "New_Project"）
echo '{"command":"create_project","name":"my_board","path":"/path/to/dir"}' | ...
```

#### 格式 B：JSON-RPC 2.0（MCP 标准协议）

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "tools/call",
  "params": {
    "name": "<命令名>",
    "arguments": {
      "<参数1>": "<值1>"
    }
  }
}
```

### 1.3 响应格式

自定义格式响应：
```json
{
  "success": true/false,
  "message": "...",
  "...": "其他结果数据",
  "_backend": "swig",
  "_realtime": false
}
```

## 2. 完整命令参考（46 个工具）

### 2.1 项目管理

| 命令 | 说明 | 必需参数 |
|---|---|---|
| `create_project` | 创建新 KiCAD 项目 | `name`(项目名), `path`(目录路径) |
| `open_project` | 打开已有项目 | `filename`(.kicad_pro 或 .kicad_pcb 路径) |
| `save_project` | 保存当前项目 | 无必需参数，可选 `filename`(另存为路径) |
| `snapshot_project` | 创建项目快照 | 可选 `step`(步骤号), `label`(标签) |
| `get_project_info` | 获取项目信息 | 无参数 |

### 2.2 板框与布局

| 命令 | 说明 | 必需参数 |
|---|---|---|
| `set_board_size` | 设置板尺寸 | `width`(mm), `height`(mm) |
| `add_board_outline` | 绘制板框 | `shape`(rectangle/rounded_rectangle/circle/polygon), 对应尺寸参数 |
| `get_board_info` | 获取板信息 | 无参数 |
| `get_board_extents` | 获取板边界框 | 可选 `unit`(mm/inch) |
| `get_board_2d_view` | 生成 2D 预览图 | 可选 `width`, `height`, `format`(png/jpg/svg), `responseMode`(inline/file) |
| `get_layer_list` | 列出所有层 | 无参数 |
| `add_layer` | 添加自定义层 | `layerName` |
| `set_active_layer` | 设置当前活动层 | `layerName`(如 F.Cu, B.Cu) |
| `add_mounting_hole` | 添加安装孔 | `position`{x,y}, `diameter`(mm) |
| `add_board_text` | 添加丝印文字 | `text`, `x`, `y`；可选 `layer`, `size`, `thickness` |

### 2.3 元件操作

| 命令 | 说明 | 必需参数 |
|---|---|---|
| `place_component` | 放置元件 | `reference`(如 R1), `footprint`(如 Resistor_SMD:R_0402_1005Metric), `x`, `y` |
| `move_component` | 移动元件 | `reference`, `x`, `y` |
| `rotate_component` | 旋转元件 | `reference`, `angle`(度) |
| `delete_component` | 删除元件 | `reference` |
| `edit_component` | 修改元件属性 | `reference`；可选 `value`, `footprint` |
| `get_component_properties` | 查询元件属性 | `reference` |
| `get_component_list` | 列出所有元件 | 无参数 |
| `find_component` | 搜索元件 | 可选 `reference`, `value`, `footprint`(模糊匹配) |
| `get_component_pads` | 获取焊盘信息 | `reference` |
| `get_pad_position` | 获取焊盘位置 | `reference`；可选 `padName` |
| `duplicate_component` | 复制元件 | `sourceReference`, `newReference` |
| `place_component_array` | 阵列放置 | `referencePrefix`, `footprint`, `pattern`(grid/circular), `count`, `startX`, `startY` |
| `align_components` | 对齐元件 | `references`[], `direction`(horizontal/vertical) |
| `check_courtyard_overlaps` | 检查元件间距 | 可选 `positions`(虚拟位置), `refs`, `margin` |

### 2.4 走线与布线

| 命令 | 说明 | 必需参数 |
|---|---|---|
| `add_net` | 创建电气网络 | `netName`；可选 `netClass` |
| `route_trace` | 走线 | `points`[[x,y],...], `width`(mm)；可选 `netName`, `layer` |
| `add_via` | 添加过孔 | `x`, `y`, `diameter`, `drill`(均为 mm)；可选 `netName` |
| `delete_trace` | 删除走线 | 可选 `uuid`, `position`, `net`, `layer` |
| `query_traces` | 查询走线 | 可选 `net`, `layer`, `boundingBox` |
| `query_zones` | 查询铜皮区域 | 可选 `net`, `layer`, `boundingBox` |
| `modify_trace` | 修改走线属性 | 可选 `uuid`, `position`, `width`, `layer`, `net` |
| `get_nets_list` | 列出所有网络 | 无参数 |
| `create_netclass` | 创建网络类 | `name`, `traceWidth`, `clearance` |
| `add_copper_pour` | 添加铜皮 | `netName`, `layer`, `outline`[[x,y],...] |
| `route_pad_to_pad` | 焊盘到焊盘走线 | 参考具体参数 |
| `route_differential_pair` | 差分对走线 | `positiveName`, `negativeName`, `width`, `gap`, `points` |
| `add_gnd_stitching_vias` | GND 缝合过孔 | 可选 `gndNet`, `strategies`, `spacing`, `clearance` |
| `copy_routing_pattern` | 复制布线模式 | `sourceRefs`[], `targetRefs`[] |
| `refill_zones` | 重填铜皮 | 无参数 |

### 2.5 封装库与符号库

| 命令 | 说明 | 必需参数 |
|---|---|---|
| `list_libraries` | 列出封装库 | 无参数 |
| `search_footprints` | 搜索封装 | `query`；可选 `library` |
| `list_library_footprints` | 列出库内封装 | `library` |
| `get_footprint_info` | 封装详情 | `library`, `footprint` |
| `list_symbol_libraries` | 列出符号库 | 无参数 |
| `search_symbols` | 搜索符号 | `query` |
| `list_library_symbols` | 列出库内符号 | `library` |
| `get_symbol_info` | 符号详情 | `library`, `symbol` |

### 2.6 设计规则

| 命令 | 说明 | 必需参数 |
|---|---|---|
| `set_design_rules` | 设置设计规则 | 可选 `clearance`, `trackWidth`, `viaDiameter`, `viaDrill` |
| `get_design_rules` | 获取设计规则 | 无参数 |
| `run_drc` | 运行 DRC | 可选 `includeWarnings` |
| `get_drc_violations` | 获取 DRC 违规 | 无参数 |

### 2.7 导出

| 命令 | 说明 | 必需参数 |
|---|---|---|
| `export_gerber` | 导出 Gerber | `outputPath`；可选 `layers`, `includeDrillFiles` |
| `export_pdf` | 导出 PDF | `outputPath`；可选 `layers`, `colorMode` |
| `export_svg` | 导出 SVG | `outputPath`；可选 `layers` |
| `export_3d` | 导出 3D 模型 | `outputPath`；可选 `format`(step/vrml) |
| `export_bom` | 导出 BOM | `outputPath`；可选 `format`(csv/xml/html), `groupByValue` |

### 2.8 原理图

| 命令 | 说明 | 必需参数 |
|---|---|---|
| `create_schematic` | 创建原理图 | `filename` |
| `load_schematic` | 加载原理图 | `filename` |
| `add_schematic_component` | 添加原理图元件 | `reference`, `symbol`(如 Device:R), `x`, `y`；可选 `value` |
| `add_schematic_wire` | 画导线 | `schematicPath`, `waypoints`[[x,y],...] |
| `add_schematic_net_label` | 添加网络标签 | `schematicPath`, `netName`；可选 `position`, `componentRef`, `pinNumber` |
| `add_no_connect` | 添加未连接标记 | 参数参考具体定义 |
| `connect_to_net` | 连接引脚到网络 | `schematicPath`, `componentRef`, `pinName`, `netName` |
| `connect_passthrough` | 直通连接两个连接器 | `schematicPath`, `sourceRef`, `targetRef`；可选 `netPrefix` |
| `get_schematic_pin_locations` | 获取引脚坐标 | `schematicPath`, `reference` |
| `get_net_connections` | 查询网络连接 | `schematicPath`, `netName` |
| `get_wire_connections` | 查询导线连接 | `schematicPath`；可选 `reference`, `pin`, `x`, `y` |
| `run_erc` | 运行 ERC | `schematicPath` |
| `generate_netlist` | 生成网表 | `schematicPath` |
| `sync_schematic_to_board` | 同步原理图到 PCB | 可选 `schematicPath`, `boardPath` |
| `export_netlist` | 导出网表文件 | 参数参考具体定义 |
| `export_schematic_pdf` | 导出原理图 PDF | `schematicPath`, `outputPath` |
| `export_schematic_svg` | 导出原理图 SVG | 参数参考具体定义 |

### 2.9 JLCPCB 查询

| 命令 | 说明 | 必需参数 |
|---|---|---|
| `download_jlcpcb_database` | 下载 JLCPCB 元件库 | 无参数 |
| `search_jlcpcb_parts` | 搜索 JLCPCB 元件 | `query` |
| `get_jlcpcb_part` | 获取元件详情 | `lcsc` 编号 |
| `suggest_jlcpcb_alternatives` | 推荐替代元件 | 参数参考具体定义 |

### 2.10 UI 控制

| 命令 | 说明 | 必需参数 |
|---|---|---|
| `check_kicad_ui` | 检查 KiCAD 界面状态 | 无参数 |
| `launch_kicad_ui` | 启动 KiCAD 界面 | 可选 `projectPath` |

## 3. 典型工作流程

### 3.1 完整 PCB 设计流程

```
Step 1: 创建项目
  create_project → create_schematic

Step 2: 画原理图
  add_schematic_component (放置所有元件)
  add_schematic_wire (连接导线)
  add_schematic_net_label (添加网络标签)
  run_erc (检查电气规则)

Step 3: 生成网表并同步到 PCB
  generate_netlist
  sync_schematic_to_board

Step 4: PCB 布局
  set_board_size / add_board_outline
  place_component (或从原理图同步后手动调整位置)
  move_component / rotate_component

Step 5: PCB 布线
  add_net (创建网络)
  route_trace (走线)
  add_via (过孔)
  add_copper_pour (铺铜)

Step 6: 检查与导出
  run_drc (设计规则检查)
  export_gerber (生成制造文件)
  export_bom (生成 BOM)
```

### 3.2 纯 PCB 快速设计（不用原理图）

```
create_project
add_board_outline
place_component × N (直接放元件)
route_trace (手动走线)
run_drc
export_gerber
```

## 4. KiCAD 标准层名

| 层名 | 含义 |
|---|---|
| `F.Cu` | 顶层铜层 |
| `B.Cu` | 底层铜层 |
| `F.SilkS` | 顶层丝印 |
| `B.SilkS` | 底层丝印 |
| `F.Mask` | 顶层阻焊 |
| `B.Mask` | 底层阻焊 |
| `Edge.Cuts` | 板框（外形切割线） |
| `F.Paste` | 顶层锡膏 |
| `B.Paste` | 底层锡膏 |
| `Dwgs.User` | 用户图纸层 |
| `User.1` | 自定义层 1 |

## 5. 常用封装库名格式

KiCAD 标准 footprint 库格式为 `库名:封装名`：

```text
被动件:
  Resistor_SMD:R_0402_1005Metric     (0402 电阻)
  Resistor_SMD:R_0603_1608Metric     (0603 电阻)
  Capacitor_SMD:C_0402_1005Metric    (0402 电容)
  Capacitor_SMD:C_0603_1608Metric    (0603 电容)

连接器:
  Connector_FFC-FPC:Hirose_FH12-14S-0.5SH_1x14-1MP_P0.50mm_Horizontal
  Connector_FFC-FPC:Molex_502244-1531_1x15-1MP_P0.50mm_Horizontal

IC:
  Package_DFN_QFN:QFN-28-1EP_4x4mm_P0.4mm_EP2.5x2.5mm
  Package_LGA:LGA-28_5.2x3.8mm_P0.5mm  (如需自建)

安装孔:
  MountingHole:MountingHole_2.2mm_M2
```

**注意：** BNO085 SIP 是 LGA-28 5.2×3.8mm 0.5mm 间距，标准库中没有此封装，需要自建或通过 `search_footprints` 查找相似封装。

## 6. 坐标系统

- 所有坐标单位为毫米 (mm)
- 原点 (0,0) 默认在板框左上角
- X 轴向右为正，Y 轴向下为正
- 角度：顺时针为正，单位为度

## 7. 注意事项

1. **多命令会话**：进程持续运行，通过 stdin 逐行读取命令，每行一个 JSON。可以在一个进程内连续操作，board 状态在会话内保持。但如果每次用 `echo '...' | python3 ...` 方式调用，每条命令就是独立进程，需要每次先 `open_project`。**推荐使用 printf 发送多行命令以保持会话：**

```bash
printf '{"command":"open_project","params":{"filename":"/path/to/board.kicad_pcb"}}\n{"command":"add_board_outline","params":{"shape":"rectangle","width":10,"height":12}}\n{"command":"place_component","params":{"reference":"R1","footprint":"Resistor_SMD:R_0402_1005Metric","x":5,"y":3}}\n' \
  | PYTHONPATH="" python3 /tmp/KiCAD-MCP-Server/python/kicad_interface.py 2>/dev/null
```

2. **参数必须在 `params` 内**：使用自定义格式时，所有参数放在 `params` 对象中，不要放在根级。

3. **AUTO-SAVE 机制**：修改类命令（place_component, move_component, route_trace 等）执行成功后会自动保存到磁盘。每个修改命令后无需手动 save_project。但读取类命令（get_board_info, query_traces 等）不会触发保存。

4. **自建封装**：如果标准库中找不到合适的 footprint（如 BNO085 SIP），需要先在 KiCAD 中手动创建封装库，或通过修改 .kicad_pcb 文件直接添加。

5. **原理图→PCB 流程**：推荐完整走 原理图→网表→同步→PCB 的标准流程。也可以跳过原理图，直接在 PCB 上放元件和走线，但此时不会自动生成网表连接关系。

6. **PIL 冲突已修复**：系统 python3-pil 与 pip Pillow 的冲突已通过修改 `kicad_interface.py` 中的路径顺序解决。pcbnew 路径使用 append，Pillow 路径使用 insert(0)。

## 8. Bash 调用示例

```bash
# 创建项目
echo '{"command":"create_project","params":{"name":"test_board","path":"/home/luxsan_aard/LuxGlove/hardware/test"}}' \
  | PYTHONPATH="" python3 /tmp/KiCAD-MCP-Server/python/kicad_interface.py 2>/dev/null

# 打开项目
echo '{"command":"open_project","params":{"filename":"/path/to/project.kicad_pcb"}}' \
  | PYTHONPATH="" python3 /tmp/KiCAD-MCP-Server/python/kicad_interface.py 2>/dev/null

# 设置板框 (10mm × 12mm)
echo '{"command":"add_board_outline","params":{"shape":"rectangle","width":10,"height":12}}' \
  | PYTHONPATH="" python3 /tmp/KiCAD-MCP-Server/python/kicad_interface.py 2>/dev/null

# 放置 0402 电阻
echo '{"command":"place_component","params":{"reference":"R1","footprint":"Resistor_SMD:R_0402_1005Metric","x":5,"y":3}}' \
  | PYTHONPATH="" python3 /tmp/KiCAD-MCP-Server/python/kicad_interface.py 2>/dev/null

# 走线
echo '{"command":"route_trace","params":{"points":[[5,3],[7,3],[7,5]],"width":0.2,"netName":"SPI_SCK","layer":"F.Cu"}}' \
  | PYTHONPATH="" python3 /tmp/KiCAD-MCP-Server/python/kicad_interface.py 2>/dev/null

# DRC 检查
echo '{"command":"run_drc","params":{}}' \
  | PYTHONPATH="" python3 /tmp/KiCAD-MCP-Server/python/kicad_interface.py 2>/dev/null

# 导出 Gerber
echo '{"command":"export_gerber","params":{"outputPath":"/path/to/gerber_output"}}' \
  | PYTHONPATH="" python3 /tmp/KiCAD-MCP-Server/python/kicad_interface.py 2>/dev/null

# 查看 2D 预览
echo '{"command":"get_board_2d_view","params":{"responseMode":"file","format":"png"}}' \
  | PYTHONPATH="" python3 /tmp/KiCAD-MCP-Server/python/kicad_interface.py 2>/dev/null
```
