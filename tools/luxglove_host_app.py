#!/usr/bin/env python3
"""PyQt host application for LuxGlove IMU bring-up."""

from __future__ import annotations

import json
import math
import socket
import sys
import threading
import time
from pathlib import Path
from typing import Any

from luxglove_imu_protocol import BinaryFrame, BinaryFrameStream, ProtocolError, classify_line

try:
    from PyQt6 import QtCore, QtGui, QtWidgets

    QT6 = True
    Signal = QtCore.pyqtSignal
except ImportError:
    from PyQt5 import QtCore, QtGui, QtWidgets

    QT6 = False
    Signal = QtCore.pyqtSignal

try:
    import serial
    from serial.tools import list_ports
except ImportError:
    serial = None
    list_ports = None


DEFAULT_BAUD = 460800
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MUJOCO_MODEL = str(
    PROJECT_ROOT / "models" / "doglove" / "hand_meshes" / "leap_hand" / "scene.xml"
)
DEFAULT_IMU_UDP_BIND = "0.0.0.0"
DEFAULT_IMU_UDP_DATA_PORT = 5011
DEFAULT_IMU_UDP_COMMAND_HOST = "255.255.255.255"
DEFAULT_IMU_UDP_COMMAND_PORT = 5012
DEFAULT_UDP_HOST = "127.0.0.1"
DEFAULT_UDP_PORT = 5010


def qt_align_center() -> Any:
    return QtCore.Qt.AlignmentFlag.AlignCenter if QT6 else QtCore.Qt.AlignCenter


def qt_keep_aspect_ratio() -> Any:
    return QtCore.Qt.AspectRatioMode.KeepAspectRatio if QT6 else QtCore.Qt.KeepAspectRatio


def qt_smooth_transform() -> Any:
    return (
        QtCore.Qt.TransformationMode.SmoothTransformation
        if QT6
        else QtCore.Qt.SmoothTransformation
    )


def painter_antialiasing() -> Any:
    return (
        QtGui.QPainter.RenderHint.Antialiasing
        if QT6
        else QtGui.QPainter.Antialiasing
    )


def process_merged_channels() -> Any:
    return (
        QtCore.QProcess.ProcessChannelMode.MergedChannels
        if QT6
        else QtCore.QProcess.MergedChannels
    )


def standard_icon(widget: QtWidgets.QWidget, name: str) -> QtGui.QIcon:
    enum = QtWidgets.QStyle.StandardPixmap if QT6 else QtWidgets.QStyle
    return widget.style().standardIcon(getattr(enum, name))


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def midpoint(a: QtCore.QPointF, b: QtCore.QPointF) -> QtCore.QPointF:
    return QtCore.QPointF((a.x() + b.x()) * 0.5, (a.y() + b.y()) * 0.5)


def quaternion_to_euler_deg(qx: float, qy: float, qz: float, qw: float) -> dict[str, float]:
    norm = math.sqrt(qw * qw + qx * qx + qy * qy + qz * qz)
    if norm <= 0.000001:
        qw, qx, qy, qz = 1.0, 0.0, 0.0, 0.0
    else:
        qw, qx, qy, qz = qw / norm, qx / norm, qy / norm, qz / norm

    yaw = math.atan2(
        2.0 * (qx * qy + qz * qw),
        qx * qx - qy * qy - qz * qz + qw * qw,
    )
    pitch_arg = clamp(-2.0 * (qx * qz - qy * qw), -1.0, 1.0)
    pitch = math.asin(pitch_arg)
    roll = math.atan2(
        2.0 * (qy * qz + qx * qw),
        -qx * qx - qy * qy + qz * qz + qw * qw,
    )
    return {
        "yaw_deg": math.degrees(yaw),
        "pitch_deg": math.degrees(pitch),
        "roll_deg": math.degrees(roll),
    }


def looks_like_text_chunk(chunk: bytes) -> bool:
    if not chunk:
        return False
    if not (
        chunk.startswith(b"#")
        or chunk.startswith(b"F,")
        or chunk.startswith(b"I,")
        or chunk.startswith(b"T,")
        or chunk.startswith(b"ERR")
    ):
        return False
    return all(byte in (9, 10, 13) or 32 <= byte <= 126 for byte in chunk)


class SerialWorker(QtCore.QThread):
    line_received = Signal(str)
    imu_received = Signal(dict)
    finger_received = Signal(dict)
    stats_received = Signal(dict)
    status_received = Signal(str)
    connection_changed = Signal(bool, str)
    error_received = Signal(str)

    def __init__(self, port: str, baud: int, parent: QtCore.QObject | None = None):
        super().__init__(parent)
        self.port = port
        self.baud = baud
        self._stop_event = threading.Event()
        self._write_lock = threading.Lock()
        self._serial: Any = None

    def stop(self) -> None:
        self._stop_event.set()
        with self._write_lock:
            if self._serial is not None:
                try:
                    self._serial.cancel_read()
                except Exception:
                    pass

    def send_command(self, command: str) -> None:
        if not command:
            return
        with self._write_lock:
            if self._serial is None or not self._serial.is_open:
                self.error_received.emit("串口未连接，命令未发送")
                return
            self._serial.write(command[0].encode("ascii", errors="ignore"))
            self._serial.flush()

    def run(self) -> None:
        if serial is None:
            self.error_received.emit(
                "缺少 pyserial：请先执行 python3 -m pip install pyserial"
            )
            self.connection_changed.emit(False, "pyserial 缺失")
            return

        try:
            with serial.Serial(self.port, self.baud, timeout=0.15) as ser:
                self._serial = ser
                self.connection_changed.emit(True, f"{self.port} @ {self.baud}")
                while not self._stop_event.is_set():
                    raw = ser.readline()
                    if not raw:
                        continue
                    line = raw.decode("utf-8", errors="replace").strip()
                    if not line:
                        continue
                    self.line_received.emit(line)
                    try:
                        kind, payload = classify_line(line)
                    except (ProtocolError, ValueError) as exc:
                        self.status_received.emit(f"跳过无法解析的串口行：{exc}")
                        continue

                    if kind == "imu":
                        self.imu_received.emit(payload)  # type: ignore[arg-type]
                    elif kind == "finger":
                        self.finger_received.emit(payload)  # type: ignore[arg-type]
                    elif kind == "stats":
                        self.stats_received.emit(payload)  # type: ignore[arg-type]
                    elif kind == "status":
                        self.status_received.emit(str(payload))
        except Exception as exc:
            self.error_received.emit(str(exc))
        finally:
            self._serial = None
            self.connection_changed.emit(False, "未连接")


    def _emit_payload(self, kind: str, payload: dict[str, Any] | str) -> None:
        if kind == "imu":
            self.imu_received.emit(payload)  # type: ignore[arg-type]
        elif kind == "finger":
            self.finger_received.emit(payload)  # type: ignore[arg-type]
        elif kind == "stats":
            self.stats_received.emit(payload)  # type: ignore[arg-type]
        elif kind == "status":
            self.status_received.emit(str(payload))

    def _handle_text_line(self, line: str) -> None:
        self.line_received.emit(line)
        try:
            kind, payload = classify_line(line)
        except (ProtocolError, ValueError) as exc:
            self.status_received.emit(f"skip unparsable serial line: {exc}")
            return
        self._emit_payload(kind, payload)

    def _handle_binary_frame(self, frame: BinaryFrame) -> None:
        if frame.kind == "stats":
            parts = [f"t={frame.payload.get('timestamp_ms', 0)}"]
            for imu_id in range(4):
                parts.append(
                    "I{imu}={samples}/gap{gap}/active{active}".format(
                        imu=imu_id,
                        samples=frame.payload.get(f"i{imu_id}_samples", "-"),
                        gap=frame.payload.get(f"i{imu_id}_max_gap_ms", "-"),
                        active=frame.payload.get(f"i{imu_id}_active", "-"),
                    )
                )
            self.line_received.emit("# stats " + " ".join(parts))
        self._emit_payload(frame.kind, frame.payload)

    def run(self) -> None:
        if serial is None:
            self.error_received.emit(
                "pyserial is missing; run: py -m pip install pyserial"
            )
            self.connection_changed.emit(False, "pyserial missing")
            return

        try:
            with serial.Serial(self.port, self.baud, timeout=0.15) as ser:
                self._serial = ser
                stream = BinaryFrameStream()
                text_buffer = bytearray()
                saw_binary = False
                self.connection_changed.emit(True, f"{self.port} @ {self.baud}")
                while not self._stop_event.is_set():
                    chunk = ser.read(256)
                    if not chunk:
                        continue

                    frames = stream.feed(chunk)
                    for frame in frames:
                        if not saw_binary:
                            saw_binary = True
                            self.status_received.emit("binary frame stream active")
                        self._handle_binary_frame(frame)

                    if frames:
                        continue

                    if looks_like_text_chunk(chunk):
                        text_buffer.extend(chunk)
                        while b"\n" in text_buffer:
                            raw_line, _, text_buffer = text_buffer.partition(b"\n")
                            line = raw_line.decode("utf-8", errors="replace").strip()
                            if line:
                                self._handle_text_line(line)
        except Exception as exc:
            self.error_received.emit(str(exc))
        finally:
            self._serial = None
            self.connection_changed.emit(False, "disconnected")


class UdpWorker(QtCore.QThread):
    line_received = Signal(str)
    imu_received = Signal(dict)
    finger_received = Signal(dict)
    stats_received = Signal(dict)
    status_received = Signal(str)
    connection_changed = Signal(bool, str)
    error_received = Signal(str)

    def __init__(
        self,
        bind_host: str,
        data_port: int,
        command_host: str,
        command_port: int,
        parent: QtCore.QObject | None = None,
    ):
        super().__init__(parent)
        self.bind_host = bind_host
        self.data_port = data_port
        self.command_host = command_host
        self.command_port = command_port
        self._stop_event = threading.Event()
        self._write_lock = threading.Lock()
        self._data_socket: socket.socket | None = None
        self._command_socket: socket.socket | None = None

    def stop(self) -> None:
        self._stop_event.set()
        for sock in (self._data_socket, self._command_socket):
            if sock is not None:
                try:
                    sock.close()
                except OSError:
                    pass

    def send_command(self, command: str) -> None:
        if not command:
            return
        with self._write_lock:
            if self._command_socket is None:
                self.error_received.emit("UDP command socket is not connected")
                return
            try:
                self._command_socket.sendto(
                    command[0].encode("ascii", errors="ignore"),
                    (self.command_host, self.command_port),
                )
            except OSError as exc:
                self.error_received.emit(f"UDP command send failed: {exc}")

    def _emit_payload(self, kind: str, payload: dict[str, Any] | str) -> None:
        if kind == "imu":
            self.imu_received.emit(payload)  # type: ignore[arg-type]
        elif kind == "finger":
            self.finger_received.emit(payload)  # type: ignore[arg-type]
        elif kind == "stats":
            self.stats_received.emit(payload)  # type: ignore[arg-type]
        elif kind == "status":
            self.status_received.emit(str(payload))

    def _handle_binary_frame(self, frame: BinaryFrame) -> None:
        if frame.kind == "stats":
            parts = [f"t={frame.payload.get('timestamp_ms', 0)}"]
            for imu_id in range(4):
                parts.append(
                    "I{imu}={samples}/gap{gap}/active{active}".format(
                        imu=imu_id,
                        samples=frame.payload.get(f"i{imu_id}_samples", "-"),
                        gap=frame.payload.get(f"i{imu_id}_max_gap_ms", "-"),
                        active=frame.payload.get(f"i{imu_id}_active", "-"),
                    )
                )
            self.line_received.emit("# stats " + " ".join(parts))
        self._emit_payload(frame.kind, frame.payload)

    def run(self) -> None:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as data_sock:
                with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as command_sock:
                    data_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                    data_sock.bind((self.bind_host, self.data_port))
                    data_sock.settimeout(0.2)
                    command_sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
                    self._data_socket = data_sock
                    self._command_socket = command_sock
                    stream = BinaryFrameStream()
                    self.connection_changed.emit(
                        True, f"UDP {self.bind_host}:{self.data_port}"
                    )
                    while not self._stop_event.is_set():
                        try:
                            chunk, _addr = data_sock.recvfrom(2048)
                        except socket.timeout:
                            continue
                        except OSError as exc:
                            if self._stop_event.is_set():
                                break
                            raise exc
                        for frame in stream.feed(chunk):
                            self._handle_binary_frame(frame)
        except Exception as exc:
            if not self._stop_event.is_set():
                self.error_received.emit(str(exc))
        finally:
            self._data_socket = None
            self._command_socket = None
            self.connection_changed.emit(False, "disconnected")


class FingerCanvas(QtWidgets.QWidget):
    def __init__(self, parent: QtWidgets.QWidget | None = None):
        super().__init__(parent)
        self.setMinimumSize(360, 260)
        self._angles = {"mcp": 0.0, "pip": 0.0, "dip": 0.0}
        self._alive = [False, False, False, False]

    def set_angles(self, mcp: float, pip: float, dip: float) -> None:
        self._angles = {"mcp": mcp, "pip": pip, "dip": dip}
        self.update()

    def set_alive(self, alive: list[bool]) -> None:
        self._alive = alive[:4]
        self.update()

    def paintEvent(self, event: QtGui.QPaintEvent) -> None:
        del event
        painter = QtGui.QPainter(self)
        painter.setRenderHint(painter_antialiasing(), True)
        rect = self.rect().adjusted(14, 14, -14, -14)
        painter.fillRect(self.rect(), QtGui.QColor("#f8fafc"))

        painter.setPen(QtGui.QPen(QtGui.QColor("#d5dce8"), 1))
        painter.drawRoundedRect(rect, 8, 8)

        origin = QtCore.QPointF(rect.left() + 58, rect.center().y() + 38)
        segment_lengths = [105.0, 82.0, 62.0]
        bend_angles = [
            clamp(self._angles["mcp"], -90.0, 120.0),
            clamp(self._angles["pip"], -90.0, 120.0),
            clamp(self._angles["dip"], -90.0, 120.0),
        ]

        points = [origin]
        heading = math.radians(-8.0)
        for length, bend in zip(segment_lengths, bend_angles):
            heading -= math.radians(bend)
            last = points[-1]
            points.append(
                QtCore.QPointF(
                    last.x() + math.cos(heading) * length,
                    last.y() + math.sin(heading) * length,
                )
            )

        segment_pen = QtGui.QPen(QtGui.QColor("#0f172a"), 11)
        segment_pen.setCapStyle(
            QtCore.Qt.PenCapStyle.RoundCap if QT6 else QtCore.Qt.RoundCap
        )
        painter.setPen(segment_pen)
        for start, end in zip(points[:-1], points[1:]):
            painter.drawLine(start, end)

        joint_pen = QtGui.QPen(QtGui.QColor("#334155"), 2)
        painter.setPen(joint_pen)
        painter.setBrush(QtGui.QColor("#ffffff"))
        for point in points:
            painter.drawEllipse(point, 8, 8)

        imu_points = [
            QtCore.QPointF(origin.x() - 28, origin.y() + 28),
            midpoint(points[0], points[1]),
            midpoint(points[1], points[2]),
            midpoint(points[2], points[3]),
        ]
        font = painter.font()
        font.setPointSize(9)
        font.setBold(True)
        painter.setFont(font)
        for idx, point in enumerate(imu_points):
            color = QtGui.QColor("#16a34a" if self._alive[idx] else "#cbd5e1")
            painter.setBrush(color)
            painter.setPen(QtGui.QPen(QtGui.QColor("#0f172a"), 1))
            painter.drawEllipse(point, 10, 10)
            painter.setPen(QtGui.QColor("#0f172a"))
            painter.drawText(
                QtCore.QRectF(point.x() - 24, point.y() + 12, 48, 18),
                qt_align_center(),
                f"IMU{idx}",
            )

        painter.setPen(QtGui.QColor("#475569"))
        painter.drawText(
            rect.adjusted(12, 8, -12, -8),
            QtCore.Qt.AlignmentFlag.AlignLeft | QtCore.Qt.AlignmentFlag.AlignTop,
            f"MCP {self._angles['mcp']:+.1f} deg   "
            f"PIP {self._angles['pip']:+.1f} deg   "
            f"DIP {self._angles['dip']:+.1f} deg",
        )


class LuxGloveHostWindow(QtWidgets.QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("LuxGlove IMU 上位机")
        self.resize(1180, 760)

        self.worker: SerialWorker | UdpWorker | None = None
        self.mujoco_process: QtCore.QProcess | None = None
        self.udp_socket: socket.socket | None = None
        self.last_data_monotonic = 0.0
        self.imu_state: dict[int, dict[str, Any]] = {
            idx: {"last_host": 0.0, "stats": {}, "frame": {}} for idx in range(4)
        }
        self.finger_state: dict[str, float] = {
            "mcp_deg": 0.0,
            "pip_deg": 0.0,
            "dip_deg": 0.0,
            "total_deg": 0.0,
        }

        self._build_ui()
        self._wire_ui()
        self.refresh_ports()

        self.ui_timer = QtCore.QTimer(self)
        self.ui_timer.timeout.connect(self.refresh_live_status)
        self.ui_timer.start(250)

    def _build_ui(self) -> None:
        central = QtWidgets.QWidget(self)
        self.setCentralWidget(central)
        root = QtWidgets.QVBoxLayout(central)
        root.setContentsMargins(14, 14, 14, 14)
        root.setSpacing(10)

        serial_box = QtWidgets.QGroupBox("串口和 IMU 控制")
        serial_layout = QtWidgets.QGridLayout(serial_box)
        serial_layout.setHorizontalSpacing(8)
        serial_layout.setVerticalSpacing(8)

        self.transport_combo = QtWidgets.QComboBox()
        self.transport_combo.addItems(["USB/Serial", "WiFi UDP"])
        self.port_combo = QtWidgets.QComboBox()
        self.port_combo.setMinimumWidth(190)
        self.baud_spin = QtWidgets.QSpinBox()
        self.baud_spin.setRange(9600, 2000000)
        self.baud_spin.setValue(DEFAULT_BAUD)
        self.baud_spin.setSingleStep(115200)
        self.imu_udp_bind = QtWidgets.QLineEdit(DEFAULT_IMU_UDP_BIND)
        self.imu_udp_bind.setMinimumWidth(110)
        self.imu_udp_port = QtWidgets.QSpinBox()
        self.imu_udp_port.setRange(1024, 65535)
        self.imu_udp_port.setValue(DEFAULT_IMU_UDP_DATA_PORT)
        self.imu_command_host = QtWidgets.QLineEdit(DEFAULT_IMU_UDP_COMMAND_HOST)
        self.imu_command_host.setMinimumWidth(150)
        self.imu_command_port = QtWidgets.QSpinBox()
        self.imu_command_port.setRange(1024, 65535)
        self.imu_command_port.setValue(DEFAULT_IMU_UDP_COMMAND_PORT)

        self.refresh_button = QtWidgets.QPushButton("刷新")
        self.refresh_button.setIcon(standard_icon(self, "SP_BrowserReload"))
        self.connect_button = QtWidgets.QPushButton("连接")
        self.connect_button.setIcon(standard_icon(self, "SP_DialogApplyButton"))
        self.zero_button = QtWidgets.QPushButton("伸直校准 c")
        self.pause_button = QtWidgets.QPushButton("暂停/继续 p")
        self.reinit_button = QtWidgets.QPushButton("重初始化 r")
        self.query_button = QtWidgets.QPushButton("命令帮助 ?")
        for button in [
            self.zero_button,
            self.pause_button,
            self.reinit_button,
            self.query_button,
        ]:
            button.setEnabled(False)

        self.connection_dot = QtWidgets.QLabel()
        self.connection_dot.setFixedSize(14, 14)
        self.connection_text = QtWidgets.QLabel("未连接")
        self.last_data_text = QtWidgets.QLabel("等待数据")

        serial_layout.addWidget(QtWidgets.QLabel("端口"), 0, 0)
        serial_layout.addWidget(self.port_combo, 0, 1)
        serial_layout.addWidget(QtWidgets.QLabel("波特率"), 0, 2)
        serial_layout.addWidget(self.baud_spin, 0, 3)
        serial_layout.addWidget(self.refresh_button, 0, 4)
        serial_layout.addWidget(self.connect_button, 0, 5)
        serial_layout.addWidget(self.zero_button, 1, 1)
        serial_layout.addWidget(self.pause_button, 1, 2)
        serial_layout.addWidget(self.reinit_button, 1, 3)
        serial_layout.addWidget(self.query_button, 1, 4)
        serial_layout.addWidget(self.connection_dot, 1, 5)
        serial_layout.addWidget(self.connection_text, 1, 6)
        serial_layout.addWidget(self.last_data_text, 0, 6)
        serial_layout.setColumnStretch(6, 1)
        serial_layout.addWidget(QtWidgets.QLabel("Source"), 2, 0)
        serial_layout.addWidget(self.transport_combo, 2, 1)
        serial_layout.addWidget(QtWidgets.QLabel("UDP listen"), 2, 2)
        serial_layout.addWidget(self.imu_udp_bind, 2, 3)
        serial_layout.addWidget(self.imu_udp_port, 2, 4)
        serial_layout.addWidget(QtWidgets.QLabel("UDP cmd"), 3, 0)
        serial_layout.addWidget(self.imu_command_host, 3, 1, 1, 2)
        serial_layout.addWidget(self.imu_command_port, 3, 3)
        root.addWidget(serial_box)

        splitter = QtWidgets.QSplitter()
        root.addWidget(splitter, 1)

        left = QtWidgets.QWidget()
        left_layout = QtWidgets.QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(10)

        imu_box = QtWidgets.QGroupBox("IMU 连接状态")
        imu_layout = QtWidgets.QVBoxLayout(imu_box)
        self.imu_table = QtWidgets.QTableWidget(4, 8)
        self.imu_table.setHorizontalHeaderLabels(
            ["IMU", "状态", "age(ms)", "samples/s", "max gap", "yaw", "pitch", "roll"]
        )
        self.imu_table.verticalHeader().setVisible(False)
        self.imu_table.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers if QT6 else QtWidgets.QAbstractItemView.NoEditTriggers)
        self.imu_table.setSelectionMode(QtWidgets.QAbstractItemView.SelectionMode.NoSelection if QT6 else QtWidgets.QAbstractItemView.NoSelection)
        self.imu_table.horizontalHeader().setStretchLastSection(True)
        for row in range(4):
            for col in range(8):
                item = QtWidgets.QTableWidgetItem("")
                item.setTextAlignment(qt_align_center())
                self.imu_table.setItem(row, col, item)
            self.imu_table.item(row, 0).setText(f"IMU{row}")
        imu_layout.addWidget(self.imu_table)
        left_layout.addWidget(imu_box, 2)

        log_box = QtWidgets.QGroupBox("串口日志")
        log_layout = QtWidgets.QVBoxLayout(log_box)
        self.raw_log = QtWidgets.QPlainTextEdit()
        self.raw_log.setReadOnly(True)
        self.raw_log.document().setMaximumBlockCount(500)
        log_layout.addWidget(self.raw_log)
        left_layout.addWidget(log_box, 3)

        right = QtWidgets.QWidget()
        right_layout = QtWidgets.QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(10)

        finger_box = QtWidgets.QGroupBox("单根手指模拟位置")
        finger_layout = QtWidgets.QVBoxLayout(finger_box)
        self.finger_canvas = FingerCanvas()
        finger_layout.addWidget(self.finger_canvas, 1)
        self.joint_table = QtWidgets.QTableWidget(4, 2)
        self.joint_table.setHorizontalHeaderLabels(["关节", "角度 deg"])
        self.joint_table.verticalHeader().setVisible(False)
        self.joint_table.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers if QT6 else QtWidgets.QAbstractItemView.NoEditTriggers)
        self.joint_table.setSelectionMode(QtWidgets.QAbstractItemView.SelectionMode.NoSelection if QT6 else QtWidgets.QAbstractItemView.NoSelection)
        self.joint_table.horizontalHeader().setStretchLastSection(True)
        for row, name in enumerate(["MCP", "PIP", "DIP", "TOTAL"]):
            name_item = QtWidgets.QTableWidgetItem(name)
            name_item.setTextAlignment(qt_align_center())
            value_item = QtWidgets.QTableWidgetItem("+0.00")
            value_item.setTextAlignment(qt_align_center())
            self.joint_table.setItem(row, 0, name_item)
            self.joint_table.setItem(row, 1, value_item)
        finger_layout.addWidget(self.joint_table)
        right_layout.addWidget(finger_box, 3)

        mujoco_box = QtWidgets.QGroupBox("MuJoCo 模型")
        mujoco_layout = QtWidgets.QGridLayout(mujoco_box)
        self.model_path = QtWidgets.QLineEdit(DEFAULT_MUJOCO_MODEL)
        self.browse_model_button = QtWidgets.QPushButton("选择")
        self.browse_model_button.setIcon(standard_icon(self, "SP_DialogOpenButton"))
        self.open_mujoco_button = QtWidgets.QPushButton("打开模型")
        self.open_mujoco_button.setIcon(standard_icon(self, "SP_MediaPlay"))
        self.stop_mujoco_button = QtWidgets.QPushButton("停止")
        self.stop_mujoco_button.setIcon(standard_icon(self, "SP_MediaStop"))
        self.stop_mujoco_button.setEnabled(False)
        self.udp_host = QtWidgets.QLineEdit(DEFAULT_UDP_HOST)
        self.udp_port = QtWidgets.QSpinBox()
        self.udp_port.setRange(1024, 65535)
        self.udp_port.setValue(DEFAULT_UDP_PORT)
        self.udp_enabled = QtWidgets.QCheckBox("发送手指角度到 MuJoCo")
        self.udp_enabled.setChecked(True)
        self.mujoco_status = QtWidgets.QLabel("未启动")

        mujoco_layout.addWidget(QtWidgets.QLabel("模型"), 0, 0)
        mujoco_layout.addWidget(self.model_path, 0, 1, 1, 4)
        mujoco_layout.addWidget(self.browse_model_button, 0, 5)
        mujoco_layout.addWidget(QtWidgets.QLabel("UDP"), 1, 0)
        mujoco_layout.addWidget(self.udp_host, 1, 1)
        mujoco_layout.addWidget(self.udp_port, 1, 2)
        mujoco_layout.addWidget(self.udp_enabled, 1, 3)
        mujoco_layout.addWidget(self.open_mujoco_button, 1, 4)
        mujoco_layout.addWidget(self.stop_mujoco_button, 1, 5)
        mujoco_layout.addWidget(self.mujoco_status, 2, 1, 1, 5)
        mujoco_layout.setColumnStretch(1, 1)
        right_layout.addWidget(mujoco_box)

        splitter.addWidget(left)
        splitter.addWidget(right)
        splitter.setSizes([620, 520])

        self.set_connection_badge(False, "未连接")

    def _wire_ui(self) -> None:
        self.refresh_button.clicked.connect(self.refresh_ports)
        self.connect_button.clicked.connect(self.toggle_serial)
        self.transport_combo.currentTextChanged.connect(self.update_transport_controls)
        self.zero_button.clicked.connect(lambda: self.send_serial_command("c", "伸直校准"))
        self.pause_button.clicked.connect(lambda: self.send_serial_command("p", "暂停/继续"))
        self.reinit_button.clicked.connect(lambda: self.send_serial_command("r", "重初始化"))
        self.query_button.clicked.connect(lambda: self.send_serial_command("?", "命令帮助"))
        self.browse_model_button.clicked.connect(self.browse_mujoco_model)
        self.open_mujoco_button.clicked.connect(self.start_mujoco)
        self.stop_mujoco_button.clicked.connect(self.stop_mujoco)
        self.update_transport_controls()

    def update_transport_controls(self) -> None:
        serial_mode = self.transport_combo.currentText() == "USB/Serial"
        connected = self.worker is not None
        self.port_combo.setEnabled(serial_mode and not connected)
        self.baud_spin.setEnabled(serial_mode and not connected)
        self.refresh_button.setEnabled(serial_mode and not connected)
        self.imu_udp_bind.setEnabled(not serial_mode and not connected)
        self.imu_udp_port.setEnabled(not serial_mode and not connected)
        self.imu_command_host.setEnabled(not serial_mode and not connected)
        self.imu_command_port.setEnabled(not serial_mode and not connected)
        self.transport_combo.setEnabled(not connected)

    def refresh_ports(self) -> None:
        current = self.port_combo.currentText()
        self.port_combo.clear()
        ports: list[str] = []
        if list_ports is not None:
            for port in list_ports.comports():
                ports.append(port.device)
        for candidate in ["/dev/ttyUSB0", "/dev/ttyACM0"]:
            if Path(candidate).exists() and candidate not in ports:
                ports.append(candidate)
        if not ports:
            self.port_combo.addItem("/dev/ttyUSB0")
        else:
            self.port_combo.addItems(ports)
        if current:
            idx = self.port_combo.findText(current)
            if idx >= 0:
                self.port_combo.setCurrentIndex(idx)

    def toggle_serial(self) -> None:
        if self.worker is not None:
            self.disconnect_serial()
            return
        if self.transport_combo.currentText() == "USB/Serial":
            port = self.port_combo.currentText().strip()
            if not port:
                QtWidgets.QMessageBox.warning(self, "串口", "请选择串口端口")
                return
            self.worker = SerialWorker(port, int(self.baud_spin.value()), self)
        else:
            bind_host = self.imu_udp_bind.text().strip() or DEFAULT_IMU_UDP_BIND
            command_host = (
                self.imu_command_host.text().strip() or DEFAULT_IMU_UDP_COMMAND_HOST
            )
            self.worker = UdpWorker(
                bind_host,
                int(self.imu_udp_port.value()),
                command_host,
                int(self.imu_command_port.value()),
                self,
            )
        self.worker.line_received.connect(self.append_raw_line)
        self.worker.imu_received.connect(self.handle_imu_frame)
        self.worker.finger_received.connect(self.handle_finger_frame)
        self.worker.stats_received.connect(self.handle_stats_frame)
        self.worker.status_received.connect(self.handle_status_line)
        self.worker.connection_changed.connect(self.handle_connection_changed)
        self.worker.error_received.connect(self.handle_error)
        self.worker.finished.connect(self.handle_worker_finished)
        self.worker.start()
        self.connect_button.setText("断开")
        self.connect_button.setIcon(standard_icon(self, "SP_DialogCancelButton"))
        self.update_transport_controls()

    def disconnect_serial(self) -> None:
        if self.worker is None:
            return
        self.worker.stop()
        self.worker.wait(2000)

    def handle_worker_finished(self) -> None:
        self.worker = None
        self.connect_button.setText("连接")
        self.connect_button.setIcon(standard_icon(self, "SP_DialogApplyButton"))
        self.update_transport_controls()
        for button in [
            self.zero_button,
            self.pause_button,
            self.reinit_button,
            self.query_button,
        ]:
            button.setEnabled(False)

    def handle_connection_changed(self, connected: bool, text: str) -> None:
        self.set_connection_badge(connected, text)
        for button in [
            self.zero_button,
            self.pause_button,
            self.reinit_button,
            self.query_button,
        ]:
            button.setEnabled(connected)

    def set_connection_badge(self, connected: bool, text: str) -> None:
        color = "#16a34a" if connected else "#94a3b8"
        self.connection_dot.setStyleSheet(
            f"background:{color};border-radius:7px;border:1px solid #334155;"
        )
        self.connection_text.setText(text)

    def send_serial_command(self, command: str, label: str) -> None:
        if self.worker is None:
            self.handle_error("IMU source is not connected")
            return
        self.append_raw_line(f"> {command}  {label}")
        self.worker.send_command(command)

    def append_raw_line(self, line: str) -> None:
        self.raw_log.appendPlainText(line)

    def handle_error(self, text: str) -> None:
        self.append_raw_line(f"ERR: {text}")
        self.statusBar().showMessage(text, 5000)

    def handle_status_line(self, line: str) -> None:
        self.statusBar().showMessage(line, 3500)

    def handle_imu_frame(self, frame: dict[str, Any]) -> None:
        imu_id = int(frame.get("imu_id", 0))
        if imu_id not in self.imu_state:
            return
        if "yaw_deg" not in frame and all(key in frame for key in ("qx", "qy", "qz", "qw")):
            frame = dict(frame)
            frame.update(
                quaternion_to_euler_deg(
                    float(frame["qx"]),
                    float(frame["qy"]),
                    float(frame["qz"]),
                    float(frame["qw"]),
                )
            )
        self.last_data_monotonic = time.monotonic()
        self.imu_state[imu_id]["last_host"] = self.last_data_monotonic
        self.imu_state[imu_id]["frame"] = frame
        self.update_imu_row(imu_id)

    def handle_stats_frame(self, stats: dict[str, Any]) -> None:
        for imu_id in range(4):
            imu_stats = {}
            for prefix in (f"I{imu_id}_", f"i{imu_id}_"):
                imu_stats.update(
                    {
                        key[len(prefix) :]: value
                        for key, value in stats.items()
                        if key.startswith(prefix)
                    }
                )
            if imu_stats:
                self.imu_state[imu_id]["stats"] = imu_stats
                self.update_imu_row(imu_id)

    def handle_finger_frame(self, frame: dict[str, Any]) -> None:
        self.last_data_monotonic = time.monotonic()
        self.finger_state.update(
            {
                "mcp_deg": float(frame.get("mcp_deg", 0.0)),
                "pip_deg": float(frame.get("pip_deg", 0.0)),
                "dip_deg": float(frame.get("dip_deg", 0.0)),
                "total_deg": float(frame.get("total_deg", 0.0)),
            }
        )
        self.joint_table.item(0, 1).setText(f"{self.finger_state['mcp_deg']:+.2f}")
        self.joint_table.item(1, 1).setText(f"{self.finger_state['pip_deg']:+.2f}")
        self.joint_table.item(2, 1).setText(f"{self.finger_state['dip_deg']:+.2f}")
        self.joint_table.item(3, 1).setText(f"{self.finger_state['total_deg']:+.2f}")
        self.finger_canvas.set_angles(
            self.finger_state["mcp_deg"],
            self.finger_state["pip_deg"],
            self.finger_state["dip_deg"],
        )
        self.send_udp_finger_frame(frame)

    def update_imu_row(self, imu_id: int) -> None:
        state = self.imu_state[imu_id]
        frame = state.get("frame", {})
        stats = state.get("stats", {})
        row = imu_id
        last_host = float(state.get("last_host", 0.0))
        age_ms = int((time.monotonic() - last_host) * 1000) if last_host else 0
        online = last_host > 0 and age_ms < 1500

        values = [
            f"IMU{imu_id}",
            "在线" if online else "等待",
            str(age_ms) if last_host else "-",
            str(stats.get("samples", "-")),
            str(stats.get("max_gap_ms", "-")),
            self.format_optional(frame.get("yaw_deg")),
            self.format_optional(frame.get("pitch_deg")),
            self.format_optional(frame.get("roll_deg")),
        ]
        for col, value in enumerate(values):
            item = self.imu_table.item(row, col)
            item.setText(value)
            if col == 1:
                item.setForeground(QtGui.QColor("#15803d" if online else "#64748b"))

    @staticmethod
    def format_optional(value: Any) -> str:
        if value is None:
            return "-"
        return f"{float(value):+.2f}"

    def refresh_live_status(self) -> None:
        now = time.monotonic()
        alive = []
        for imu_id in range(4):
            last_host = float(self.imu_state[imu_id].get("last_host", 0.0))
            online = last_host > 0 and (now - last_host) < 1.5
            alive.append(online)
            self.update_imu_row(imu_id)
        self.finger_canvas.set_alive(alive)

        if self.last_data_monotonic:
            age_ms = int((now - self.last_data_monotonic) * 1000)
            self.last_data_text.setText(f"最近数据 {age_ms} ms")
        else:
            self.last_data_text.setText("等待数据")

    def browse_mujoco_model(self) -> None:
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self,
            "选择 MuJoCo XML 模型",
            str(Path(self.model_path.text()).expanduser().parent),
            "MuJoCo XML (*.xml *.mjcf);;All Files (*)",
        )
        if path:
            self.model_path.setText(path)

    def start_mujoco(self) -> None:
        model = Path(self.model_path.text()).expanduser()
        if not model.exists():
            QtWidgets.QMessageBox.warning(
                self,
                "MuJoCo 模型",
                f"模型文件不存在：\n{model}",
            )
            return
        if self.mujoco_process is not None:
            self.stop_mujoco()

        script = Path(__file__).with_name("mujoco_single_finger_viewer.py")
        process = QtCore.QProcess(self)
        process.setProgram(sys.executable)
        process.setArguments(
            [
                str(script),
                "--model",
                str(model),
                "--host",
                self.udp_host.text().strip() or DEFAULT_UDP_HOST,
                "--port",
                str(int(self.udp_port.value())),
            ]
        )
        process.setProcessChannelMode(process_merged_channels())
        process.readyReadStandardOutput.connect(self.read_mujoco_output)
        process.finished.connect(self.handle_mujoco_finished)
        process.start()
        self.mujoco_process = process
        self.open_mujoco_button.setEnabled(False)
        self.stop_mujoco_button.setEnabled(True)
        self.mujoco_status.setText(
            f"启动中，UDP {self.udp_host.text()}:{self.udp_port.value()}"
        )

    def stop_mujoco(self) -> None:
        if self.mujoco_process is None:
            return
        self.mujoco_process.terminate()
        if not self.mujoco_process.waitForFinished(1500):
            self.mujoco_process.kill()
            self.mujoco_process.waitForFinished(1000)
        self.mujoco_process = None
        self.open_mujoco_button.setEnabled(True)
        self.stop_mujoco_button.setEnabled(False)
        self.mujoco_status.setText("已停止")

    def read_mujoco_output(self) -> None:
        if self.mujoco_process is None:
            return
        raw = bytes(self.mujoco_process.readAllStandardOutput())
        text = raw.decode("utf-8", errors="replace").strip()
        if text:
            for line in text.splitlines():
                self.append_raw_line(f"[MuJoCo] {line}")

    def handle_mujoco_finished(self) -> None:
        self.mujoco_process = None
        self.open_mujoco_button.setEnabled(True)
        self.stop_mujoco_button.setEnabled(False)
        self.mujoco_status.setText("未启动")

    def send_udp_finger_frame(self, frame: dict[str, Any]) -> None:
        if not self.udp_enabled.isChecked():
            return
        payload = {
            "type": "finger",
            "timestamp_ms": frame.get(
                "timestamp_ms", int(float(frame.get("host_us", 0)) / 1000.0)
            ),
            "mcp_deg": self.finger_state["mcp_deg"],
            "pip_deg": self.finger_state["pip_deg"],
            "dip_deg": self.finger_state["dip_deg"],
            "total_deg": self.finger_state["total_deg"],
        }
        try:
            if self.udp_socket is None:
                self.udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.udp_socket.sendto(
                json.dumps(payload, separators=(",", ":")).encode("utf-8"),
                (
                    self.udp_host.text().strip() or DEFAULT_UDP_HOST,
                    int(self.udp_port.value()),
                ),
            )
        except OSError as exc:
            self.statusBar().showMessage(f"UDP 发送失败：{exc}", 3000)

    def closeEvent(self, event: QtGui.QCloseEvent) -> None:
        self.disconnect_serial()
        self.stop_mujoco()
        if self.udp_socket is not None:
            self.udp_socket.close()
        super().closeEvent(event)


def main() -> int:
    app = QtWidgets.QApplication(sys.argv)
    app.setApplicationName("LuxGlove IMU Host")
    window = LuxGloveHostWindow()
    window.show()
    return app.exec() if QT6 else app.exec_()


if __name__ == "__main__":
    raise SystemExit(main())
