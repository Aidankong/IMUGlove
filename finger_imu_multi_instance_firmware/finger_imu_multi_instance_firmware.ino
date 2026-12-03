#include <Arduino.h>
#include <SPI.h>

#if defined(ARDUINO_ARCH_ESP32)
#include <WiFi.h>
#include <NetworkUdp.h>
#if __has_include("wifi_config.h")
#include "wifi_config.h"
#endif
#endif

#include "LuxBNO08xMulti.h"

// LuxGlove BNO085 four-IMU event-driven shared-SPI demo.
// Targets: STM32F103C8T6 Blue Pill + STM32duino, ESP32-S3 N16R8 + Arduino-ESP32.
//
// Each BNO085 keeps an independent SH2/SHTP session. INT falling edges only
// set ready bits; the foreground loop owns SPI and drains the selected IMU.

static const uint8_t IMU_COUNT = 4;

#if defined(ARDUINO_ARCH_ESP32)
static const char TARGET_NAME[] = "ESP32-S3 N16R8";

#ifndef LUXGLOVE_WIFI_ENABLED
#define LUXGLOVE_WIFI_ENABLED 0
#endif
#ifndef LUXGLOVE_WIFI_SSID
#define LUXGLOVE_WIFI_SSID ""
#endif
#ifndef LUXGLOVE_WIFI_PASSWORD
#define LUXGLOVE_WIFI_PASSWORD ""
#endif
#ifndef LUXGLOVE_WIFI_TARGET_IP
#define LUXGLOVE_WIFI_TARGET_IP ""
#endif
#ifndef LUXGLOVE_WIFI_DATA_PORT
#define LUXGLOVE_WIFI_DATA_PORT 5011
#endif
#ifndef LUXGLOVE_WIFI_COMMAND_PORT
#define LUXGLOVE_WIFI_COMMAND_PORT 5012
#endif
#ifndef LUXGLOVE_WIFI_CONNECT_TIMEOUT_MS
#define LUXGLOVE_WIFI_CONNECT_TIMEOUT_MS 10000
#endif
#ifndef LUXGLOVE_WIFI_RECONNECT_INTERVAL_MS
#define LUXGLOVE_WIFI_RECONNECT_INTERVAL_MS 5000
#endif
#ifndef LUXGLOVE_WIFI_STATS_INTERVAL_MS
#define LUXGLOVE_WIFI_STATS_INTERVAL_MS 5000
#endif
#ifndef LUXGLOVE_WIFI_TX_POWER
#define LUXGLOVE_WIFI_TX_POWER WIFI_POWER_2dBm
#endif

#ifndef LUXGLOVE_SPI_SCK
#define LUXGLOVE_SPI_SCK 12
#endif
#ifndef LUXGLOVE_SPI_MISO
#define LUXGLOVE_SPI_MISO 13
#endif
#ifndef LUXGLOVE_SPI_MOSI
#define LUXGLOVE_SPI_MOSI 11
#endif
#ifndef LUXGLOVE_BNO08X_RESET
#define LUXGLOVE_BNO08X_RESET 18
#endif
#ifndef LUXGLOVE_BNO08X_CS0
#define LUXGLOVE_BNO08X_CS0 10
#endif
#ifndef LUXGLOVE_BNO08X_CS1
#define LUXGLOVE_BNO08X_CS1 9
#endif
#ifndef LUXGLOVE_BNO08X_CS2
#define LUXGLOVE_BNO08X_CS2 8
#endif
#ifndef LUXGLOVE_BNO08X_CS3
#define LUXGLOVE_BNO08X_CS3 7
#endif
#ifndef LUXGLOVE_BNO08X_INT0
#define LUXGLOVE_BNO08X_INT0 4
#endif
#ifndef LUXGLOVE_BNO08X_INT1
#define LUXGLOVE_BNO08X_INT1 5
#endif
#ifndef LUXGLOVE_BNO08X_INT2
#define LUXGLOVE_BNO08X_INT2 6
#endif
#ifndef LUXGLOVE_BNO08X_INT3
#define LUXGLOVE_BNO08X_INT3 15
#endif

static const uint8_t BNO08X_CS[IMU_COUNT] = {
    LUXGLOVE_BNO08X_CS0,
    LUXGLOVE_BNO08X_CS1,
    LUXGLOVE_BNO08X_CS2,
    LUXGLOVE_BNO08X_CS3,
};
static const uint8_t BNO08X_INT[IMU_COUNT] = {
    LUXGLOVE_BNO08X_INT0,
    LUXGLOVE_BNO08X_INT1,
    LUXGLOVE_BNO08X_INT2,
    LUXGLOVE_BNO08X_INT3,
};
static const int8_t BNO08X_RESET = LUXGLOVE_BNO08X_RESET;

#elif defined(PA0)
static const char TARGET_NAME[] = "STM32F103C8T6 Blue Pill";
static const uint8_t BNO08X_CS[IMU_COUNT] = {PA0, PA1, PA2, PA3};
static const uint8_t BNO08X_INT[IMU_COUNT] = {PB0, PB1, PB10, PB11};
static const int8_t BNO08X_RESET = PA8;

#else
#error "Unsupported Arduino target. Use STM32duino or Arduino-ESP32."
#endif

static const uint32_t SERIAL_BAUD = 460800;
static const uint32_t REPORT_INTERVAL_US = 10000;       // 100 Hz generation.
static const uint32_t FINGER_OUTPUT_INTERVAL_US = 10000; // 100 Hz output.
static const uint32_t ALIGNMENT_DELAY_US = 5000;         // Buffering latency.
static const uint32_t TEXT_PRINT_INTERVAL_MS = 50;       // Debug only.
static const uint32_t STATS_INTERVAL_MS = 1000;
static const uint32_t WATCHDOG_SCAN_INTERVAL_MS = 5;
static const uint32_t SAMPLE_STALE_REINIT_MS = 250;
static const uint32_t REINIT_COOLDOWN_MS = 1000;
static const uint32_t INACTIVE_RETRY_MS = 1000;
static const uint8_t SERVICE_DRAIN_LIMIT = 6;
static const uint8_t SAMPLE_RING_SIZE = 8;
static const sh2_SensorId_t REPORT_TYPE = SH2_GAME_ROTATION_VECTOR;
static const uint8_t JOINT_COUNT = 3;

static const uint8_t FRAME_MAGIC0 = 0xA5;
static const uint8_t FRAME_MAGIC1 = 0x5A;
static const uint8_t FRAME_VERSION = 0x01;
static const uint8_t FRAME_TYPE_IMU = 0x01;
static const uint8_t FRAME_TYPE_FINGER = 0x02;
static const uint8_t FRAME_TYPE_STATS = 0x03;
static const uint8_t FRAME_PAYLOAD_MAX = 80;

struct Quaternion {
  float w;
  float x;
  float y;
  float z;
};

struct EulerDeg {
  float yaw;
  float pitch;
  float roll;
};

struct ImuSample {
  Quaternion q;
  uint64_t sensorUs;
  uint32_t hostUs;
  uint8_t status;
  uint8_t sequence;
  bool valid;
};

class FrameBuilder {
public:
  void reset() { len = 0; }

  void u8(uint8_t value) {
    if (len < FRAME_PAYLOAD_MAX) {
      bytes[len++] = value;
    }
  }

  void u16(uint16_t value) {
    u8((uint8_t)(value & 0xFF));
    u8((uint8_t)((value >> 8) & 0xFF));
  }

  void u32(uint32_t value) {
    u8((uint8_t)(value & 0xFF));
    u8((uint8_t)((value >> 8) & 0xFF));
    u8((uint8_t)((value >> 16) & 0xFF));
    u8((uint8_t)((value >> 24) & 0xFF));
  }

  void u64(uint64_t value) {
    for (uint8_t i = 0; i < 8; i++) {
      u8((uint8_t)((value >> (8 * i)) & 0xFF));
    }
  }

  void f32(float value) {
    uint32_t raw = 0;
    memcpy(&raw, &value, sizeof(raw));
    u32(raw);
  }

  uint8_t bytes[FRAME_PAYLOAD_MAX];
  uint16_t len = 0;
};

LuxBNO08xMulti imus[IMU_COUNT];
sh2_SensorValue_t sensorValue[IMU_COUNT];

static Quaternion zeroQ[IMU_COUNT];
static Quaternion latestQ[IMU_COUNT];
static Quaternion jointZeroQ[JOINT_COUNT];
static bool haveZero[IMU_COUNT] = {false, false, false, false};
static bool imuActive[IMU_COUNT] = {false, false, false, false};
static bool haveFingerZero = false;
static bool paused = false;
static bool binaryOutput = true;
static bool verboseText = false;

static ImuSample sampleRing[IMU_COUNT][SAMPLE_RING_SIZE];
static uint8_t sampleHead[IMU_COUNT] = {0, 0, 0, 0};
static uint8_t sampleCount[IMU_COUNT] = {0, 0, 0, 0};

static uint32_t lastTextPrintMs[IMU_COUNT] = {0, 0, 0, 0};
static uint32_t lastEventMs[IMU_COUNT] = {0, 0, 0, 0};
static uint32_t lastRecoveryMs[IMU_COUNT] = {0, 0, 0, 0};
static uint32_t lastInitAttemptMs[IMU_COUNT] = {0, 0, 0, 0};
static uint32_t lastTxNoInt[IMU_COUNT] = {0, 0, 0, 0};
static uint16_t initAttemptCount[IMU_COUNT] = {0, 0, 0, 0};
static uint16_t samplesThisSecond[IMU_COUNT] = {0, 0, 0, 0};
static uint32_t maxGapMs[IMU_COUNT] = {0, 0, 0, 0};
static uint32_t lastStatsMs = 0;
static uint32_t lastWatchdogScanMs = 0;
static uint32_t lastFingerOutputUs = 0;
static uint16_t frameSeq = 0;

#if defined(ARDUINO_ARCH_ESP32)
static NetworkUDP wifiDataUdp;
static NetworkUDP wifiCommandUdp;
static IPAddress wifiTargetIp;
static bool wifiUdpReady = false;
static uint32_t wifiFramesSent = 0;
static uint32_t wifiSendFailures = 0;
static uint32_t wifiCommandsReceived = 0;
static uint32_t lastWifiReconnectMs = 0;
static uint32_t lastWifiStatsMs = 0;
#endif

static volatile uint8_t intReadyMask = 0;
static volatile uint32_t intEdgeCount[IMU_COUNT] = {0, 0, 0, 0};

static const Quaternion IDENTITY_Q = {1.0f, 0.0f, 0.0f, 0.0f};

#if defined(ARDUINO_ARCH_ESP32)
#define LUX_ISR_ATTR IRAM_ATTR
#else
#define LUX_ISR_ATTR
#endif

static void markImuReadyFromIsr(const uint8_t imuId) {
  intReadyMask |= (uint8_t)(1u << imuId);
  intEdgeCount[imuId]++;
}

void LUX_ISR_ATTR imu0ReadyIsr() { markImuReadyFromIsr(0); }
void LUX_ISR_ATTR imu1ReadyIsr() { markImuReadyFromIsr(1); }
void LUX_ISR_ATTR imu2ReadyIsr() { markImuReadyFromIsr(2); }
void LUX_ISR_ATTR imu3ReadyIsr() { markImuReadyFromIsr(3); }

static uint8_t takeReadyMask() {
  noInterrupts();
  const uint8_t mask = intReadyMask;
  intReadyMask = 0;
  interrupts();
  return mask;
}

static Quaternion quatConjugate(const Quaternion q) {
  return {q.w, -q.x, -q.y, -q.z};
}

static Quaternion quatMultiply(const Quaternion a, const Quaternion b) {
  return {
      a.w * b.w - a.x * b.x - a.y * b.y - a.z * b.z,
      a.w * b.x + a.x * b.w + a.y * b.z - a.z * b.y,
      a.w * b.y - a.x * b.z + a.y * b.w + a.z * b.x,
      a.w * b.z + a.x * b.y - a.y * b.x + a.z * b.w,
  };
}

static Quaternion quatNormalize(const Quaternion q) {
  const float n = sqrtf(q.w * q.w + q.x * q.x + q.y * q.y + q.z * q.z);
  if (n <= 0.000001f) {
    return IDENTITY_Q;
  }
  return {q.w / n, q.x / n, q.y / n, q.z / n};
}

static EulerDeg quaternionToEulerDeg(const Quaternion qIn) {
  const Quaternion q = quatNormalize(qIn);
  EulerDeg e;

  e.yaw = atan2f(2.0f * (q.x * q.y + q.z * q.w),
                 (q.x * q.x - q.y * q.y - q.z * q.z + q.w * q.w));
  e.pitch = asinf(-2.0f * (q.x * q.z - q.y * q.w));
  e.roll = atan2f(2.0f * (q.y * q.z + q.x * q.w),
                  (-q.x * q.x - q.y * q.y + q.z * q.z + q.w * q.w));

  e.yaw *= RAD_TO_DEG;
  e.pitch *= RAD_TO_DEG;
  e.roll *= RAD_TO_DEG;
  return e;
}

static bool readQuaternionFromEvent(const sh2_SensorValue_t &value,
                                    Quaternion &q) {
  switch (value.sensorId) {
  case SH2_GAME_ROTATION_VECTOR:
    q = {value.un.gameRotationVector.real, value.un.gameRotationVector.i,
         value.un.gameRotationVector.j, value.un.gameRotationVector.k};
    return true;
  case SH2_ROTATION_VECTOR:
    q = {value.un.rotationVector.real, value.un.rotationVector.i,
         value.un.rotationVector.j, value.un.rotationVector.k};
    return true;
  case SH2_ARVR_STABILIZED_RV:
    q = {value.un.arvrStabilizedRV.real, value.un.arvrStabilizedRV.i,
         value.un.arvrStabilizedRV.j, value.un.arvrStabilizedRV.k};
    return true;
  default:
    return false;
  }
}

#if defined(ARDUINO_ARCH_ESP32)
static void handleCommand(const char cmd);
static void initState();
static void initAllImus();

static bool wifiConfigured() {
#if LUXGLOVE_WIFI_ENABLED
  return LUXGLOVE_WIFI_SSID[0] != '\0';
#else
  return false;
#endif
}

static void printIpAddress(const IPAddress &ip) {
  Serial.print(ip[0]);
  Serial.print('.');
  Serial.print(ip[1]);
  Serial.print('.');
  Serial.print(ip[2]);
  Serial.print('.');
  Serial.print(ip[3]);
}

static void configureWifiTargetIp() {
  if (LUXGLOVE_WIFI_TARGET_IP[0] != '\0' &&
      wifiTargetIp.fromString(LUXGLOVE_WIFI_TARGET_IP)) {
    return;
  }
  wifiTargetIp = WiFi.broadcastIP();
}

static void printWifiStatus(const char *status) {
  Serial.print(F("# wifi_"));
  Serial.print(status);
  Serial.print(F(",ip,"));
  printIpAddress(WiFi.localIP());
  Serial.print(F(",target,"));
  printIpAddress(wifiTargetIp);
  Serial.print(F(",data_port,"));
  Serial.print(LUXGLOVE_WIFI_DATA_PORT);
  Serial.print(F(",command_port,"));
  Serial.print(LUXGLOVE_WIFI_COMMAND_PORT);
  Serial.print(F(",rssi,"));
  Serial.println(WiFi.RSSI());
}

static bool beginWifiUdpSockets() {
  configureWifiTargetIp();
  const bool dataOk = wifiDataUdp.begin(WiFi.localIP(), LUXGLOVE_WIFI_DATA_PORT);
  const bool commandOk = wifiCommandUdp.begin(LUXGLOVE_WIFI_COMMAND_PORT);
  wifiUdpReady = dataOk && commandOk;
  if (wifiUdpReady) {
    printWifiStatus("connected");
  } else {
    Serial.print(F("ERR,wifi_udp_begin_failed,data,"));
    Serial.print(dataOk ? F("1") : F("0"));
    Serial.print(F(",command,"));
    Serial.println(commandOk ? F("1") : F("0"));
  }
  return wifiUdpReady;
}

static void beginWifi() {
  if (!wifiConfigured()) {
    Serial.println(F("# wifi_disabled,copy wifi_config.h.example to wifi_config.h"));
    return;
  }

  Serial.print(F("# wifi_connecting,ssid,"));
  Serial.println(LUXGLOVE_WIFI_SSID);
  WiFi.mode(WIFI_STA);
  WiFi.setTxPower(LUXGLOVE_WIFI_TX_POWER);
  WiFi.setAutoReconnect(true);
  WiFi.begin(LUXGLOVE_WIFI_SSID, LUXGLOVE_WIFI_PASSWORD);

  const uint32_t startMs = millis();
  while (WiFi.status() != WL_CONNECTED &&
         millis() - startMs < LUXGLOVE_WIFI_CONNECT_TIMEOUT_MS) {
    delay(100);
  }

  if (WiFi.status() == WL_CONNECTED) {
    beginWifiUdpSockets();
    Serial.println(F("# wifi_post_connect_reinit"));
    initState();
    initAllImus();
  } else {
    Serial.println(F("ERR,wifi_connect_failed"));
    lastWifiReconnectMs = millis();
  }
}

static void sendBinaryFrameToWifi(const uint8_t *frame, const size_t frameLen) {
  if (!wifiUdpReady || WiFi.status() != WL_CONNECTED) {
    return;
  }

  if (!wifiDataUdp.beginPacket(wifiTargetIp, LUXGLOVE_WIFI_DATA_PORT)) {
    wifiSendFailures++;
    return;
  }
  const size_t bytesWritten = wifiDataUdp.write(frame, frameLen);
  const bool sent = wifiDataUdp.endPacket() == 1 && bytesWritten == frameLen;
  if (sent) {
    wifiFramesSent++;
  } else {
    wifiSendFailures++;
  }
}

static void serviceWifiCommandPackets() {
  if (!wifiUdpReady || WiFi.status() != WL_CONNECTED) {
    return;
  }

  int packetSize = wifiCommandUdp.parsePacket();
  while (packetSize > 0) {
    while (wifiCommandUdp.available() > 0) {
      const char cmd = (char)wifiCommandUdp.read();
      if (cmd == '\r' || cmd == '\n' || cmd == ' ') {
        continue;
      }
      wifiCommandsReceived++;
      handleCommand(cmd);
    }
    packetSize = wifiCommandUdp.parsePacket();
  }
}

static void printWifiStatsIfDue() {
  const uint32_t nowMs = millis();
  if (nowMs - lastWifiStatsMs < LUXGLOVE_WIFI_STATS_INTERVAL_MS) {
    return;
  }
  lastWifiStatsMs = nowMs;
  Serial.print(F("# wifi_stats,connected,"));
  Serial.print(WiFi.status() == WL_CONNECTED ? F("1") : F("0"));
  Serial.print(F(",frames,"));
  Serial.print(wifiFramesSent);
  Serial.print(F(",fail,"));
  Serial.print(wifiSendFailures);
  Serial.print(F(",commands,"));
  Serial.print(wifiCommandsReceived);
  Serial.print(F(",rssi,"));
  Serial.println(WiFi.status() == WL_CONNECTED ? WiFi.RSSI() : 0);
}

static void serviceWifi() {
  if (!wifiConfigured()) {
    return;
  }

  if (WiFi.status() == WL_CONNECTED) {
    if (!wifiUdpReady) {
      beginWifiUdpSockets();
    }
    serviceWifiCommandPackets();
    printWifiStatsIfDue();
    return;
  }

  if (wifiUdpReady) {
    wifiUdpReady = false;
    Serial.println(F("# wifi_disconnected"));
  }

  const uint32_t nowMs = millis();
  if (nowMs - lastWifiReconnectMs >= LUXGLOVE_WIFI_RECONNECT_INTERVAL_MS) {
    lastWifiReconnectMs = nowMs;
    Serial.println(F("# wifi_reconnect"));
    WiFi.reconnect();
  }
}
#else
static void beginWifi() {}
static void serviceWifi() {}
static void sendBinaryFrameToWifi(const uint8_t *, const size_t) {}
#endif

static void writeBinaryFrameToSerial(const uint8_t *frame, const size_t frameLen) {
#if defined(ARDUINO_ARCH_ESP32)
  if (Serial.availableForWrite() < (int)frameLen) {
    return;
  }
#endif
  Serial.write(frame, frameLen);
}

static void writeBinaryFrame(uint8_t type, const uint8_t *payload,
                             uint16_t payloadLen) {
  uint8_t header[8] = {
      FRAME_MAGIC0,
      FRAME_MAGIC1,
      FRAME_VERSION,
      type,
      (uint8_t)(frameSeq & 0xFF),
      (uint8_t)((frameSeq >> 8) & 0xFF),
      (uint8_t)(payloadLen & 0xFF),
      (uint8_t)((payloadLen >> 8) & 0xFF),
  };

  uint8_t checksum = 0;
  for (uint8_t i = 2; i < sizeof(header); i++) {
    checksum ^= header[i];
  }
  for (uint16_t i = 0; i < payloadLen; i++) {
    checksum ^= payload[i];
  }

  uint8_t frame[8 + FRAME_PAYLOAD_MAX + 1];
  memcpy(frame, header, sizeof(header));
  memcpy(frame + sizeof(header), payload, payloadLen);
  frame[sizeof(header) + payloadLen] = checksum;
  const size_t frameLen = sizeof(header) + payloadLen + 1;

  sendBinaryFrameToWifi(frame, frameLen);
  writeBinaryFrameToSerial(frame, frameLen);
  frameSeq++;
}

static void emitImuFrame(const uint8_t imuId, const ImuSample &sample) {
  if (!binaryOutput) {
    return;
  }

  FrameBuilder frame;
  frame.reset();
  frame.u8(imuId);
  frame.u8(sample.status);
  frame.u8(sample.sequence);
  frame.u8(0);
  frame.u32(sample.hostUs);
  frame.u64(sample.sensorUs);
  frame.f32(sample.q.x);
  frame.f32(sample.q.y);
  frame.f32(sample.q.z);
  frame.f32(sample.q.w);
  writeBinaryFrame(FRAME_TYPE_IMU, frame.bytes, frame.len);
}

static void emitFingerFrame(uint32_t hostUs, uint32_t targetUs, float mcp,
                            float pip, float dip, float skewMs) {
  if (!binaryOutput) {
    return;
  }

  FrameBuilder frame;
  frame.reset();
  frame.u32(hostUs);
  frame.u32(targetUs);
  frame.f32(mcp);
  frame.f32(pip);
  frame.f32(dip);
  frame.f32(mcp + pip + dip);
  frame.f32(skewMs);
  writeBinaryFrame(FRAME_TYPE_FINGER, frame.bytes, frame.len);
}

static void emitStatsFrame(const uint32_t nowMs) {
  if (!binaryOutput) {
    return;
  }

  FrameBuilder frame;
  frame.reset();
  frame.u32(nowMs);
  for (uint8_t i = 0; i < IMU_COUNT; i++) {
    frame.u16(samplesThisSecond[i]);
    frame.u16((uint16_t)min(maxGapMs[i], (uint32_t)65535));
    frame.u16((uint16_t)min(imus[i].txNoInt(), (uint32_t)65535));
    frame.u8(imuActive[i] ? 1 : 0);
    frame.u8(imus[i].intAsserted() ? 1 : 0);
  }
  writeBinaryFrame(FRAME_TYPE_STATS, frame.bytes, frame.len);
}

static void holdAllChipSelectsHigh() {
  for (uint8_t i = 0; i < IMU_COUNT; i++) {
    pinMode(BNO08X_CS[i], OUTPUT);
    digitalWrite(BNO08X_CS[i], HIGH);
  }
}

static void resetAllImus() {
  pinMode(BNO08X_RESET, OUTPUT);
  digitalWrite(BNO08X_RESET, HIGH);
  delay(10);
  digitalWrite(BNO08X_RESET, LOW);
  delay(10);
  digitalWrite(BNO08X_RESET, HIGH);
  delay(300);
}

static void clearSampleBuffers() {
  for (uint8_t i = 0; i < IMU_COUNT; i++) {
    sampleHead[i] = 0;
    sampleCount[i] = 0;
    for (uint8_t n = 0; n < SAMPLE_RING_SIZE; n++) {
      sampleRing[i][n].valid = false;
    }
  }
}

static void initState() {
  for (uint8_t i = 0; i < IMU_COUNT; i++) {
    zeroQ[i] = IDENTITY_Q;
    latestQ[i] = IDENTITY_Q;
    haveZero[i] = false;
    lastTextPrintMs[i] = 0;
    lastEventMs[i] = 0;
    lastRecoveryMs[i] = 0;
    lastInitAttemptMs[i] = 0;
    lastTxNoInt[i] = 0;
    initAttemptCount[i] = 0;
    samplesThisSecond[i] = 0;
    maxGapMs[i] = 0;
  }
  for (uint8_t i = 0; i < JOINT_COUNT; i++) {
    jointZeroQ[i] = IDENTITY_Q;
  }
  haveFingerZero = false;
  lastFingerOutputUs = 0;
  clearSampleBuffers();
}

static void printProductIds(const uint8_t imuId) {
  for (int n = 0; n < imus[imuId].prodIds.numEntries; n++) {
    Serial.print(F("# product,I,"));
    Serial.print(imuId);
    Serial.print(F(",part,"));
    Serial.print(imus[imuId].prodIds.entry[n].swPartNumber);
    Serial.print(F(",version,"));
    Serial.print(imus[imuId].prodIds.entry[n].swVersionMajor);
    Serial.print(F("."));
    Serial.print(imus[imuId].prodIds.entry[n].swVersionMinor);
    Serial.print(F("."));
    Serial.print(imus[imuId].prodIds.entry[n].swVersionPatch);
    Serial.print(F(",build,"));
    Serial.println(imus[imuId].prodIds.entry[n].swBuildNumber);
  }
}

static bool initOneImu(const uint8_t imuId) {
  holdAllChipSelectsHigh();
  lastInitAttemptMs[imuId] = millis();
  initAttemptCount[imuId]++;
  if (verboseText) {
    Serial.print(F("# multi_begin,I,"));
    Serial.println(imuId);
  }

  bool ok = imus[imuId].beginSPI(imuId, BNO08X_CS[imuId], BNO08X_INT[imuId],
                                 BNO08X_RESET, &SPI, false);
  if (!ok) {
    Serial.print(F("ERR,multi_begin_failed,I,"));
    Serial.println(imuId);
    return false;
  }

  ok = imus[imuId].enableReport(REPORT_TYPE, REPORT_INTERVAL_US);
  if (!ok) {
    Serial.print(F("ERR,enable_report,I,"));
    Serial.println(imuId);
    return false;
  }

  lastRecoveryMs[imuId] = millis();
  lastTxNoInt[imuId] = imus[imuId].txNoInt();
  initAttemptCount[imuId] = 0;

  if (verboseText) {
    Serial.print(F("# report_enabled,I,"));
    Serial.print(imuId);
    Serial.print(F(",interval_us,"));
    Serial.println(REPORT_INTERVAL_US);
  }
  return true;
}

static void initAllImus() {
  for (uint8_t i = 0; i < IMU_COUNT; i++) {
    imus[i].close();
    imuActive[i] = false;
  }

  noInterrupts();
  intReadyMask = 0;
  interrupts();

  holdAllChipSelectsHigh();
  resetAllImus();

  for (uint8_t i = 0; i < IMU_COUNT; i++) {
    imuActive[i] = initOneImu(i);
  }
}

static void attachImuInterrupts() {
  attachInterrupt(digitalPinToInterrupt(BNO08X_INT[0]), imu0ReadyIsr, FALLING);
  attachInterrupt(digitalPinToInterrupt(BNO08X_INT[1]), imu1ReadyIsr, FALLING);
  attachInterrupt(digitalPinToInterrupt(BNO08X_INT[2]), imu2ReadyIsr, FALLING);
  attachInterrupt(digitalPinToInterrupt(BNO08X_INT[3]), imu3ReadyIsr, FALLING);
}

static void beginSharedSpi() {
#if defined(ARDUINO_ARCH_ESP32)
  SPI.begin(LUXGLOVE_SPI_SCK, LUXGLOVE_SPI_MISO, LUXGLOVE_SPI_MOSI);
#else
  SPI.begin();
#endif
}

static void printWiringSummary() {
  Serial.print(F("# target: "));
  Serial.println(TARGET_NAME);
#if defined(ARDUINO_ARCH_ESP32)
  Serial.print(F("# wiring shared: RST=GPIO"));
  Serial.print(BNO08X_RESET);
  Serial.print(F(" SCK=GPIO"));
  Serial.print(LUXGLOVE_SPI_SCK);
  Serial.print(F(" MISO=GPIO"));
  Serial.print(LUXGLOVE_SPI_MISO);
  Serial.print(F(" MOSI=GPIO"));
  Serial.print(LUXGLOVE_SPI_MOSI);
  Serial.println(F(" PS0=3V3 PS1=3V3"));
  for (uint8_t i = 0; i < IMU_COUNT; i++) {
    Serial.print(F("# imu"));
    Serial.print(i);
    Serial.print(F(": CS=GPIO"));
    Serial.print(BNO08X_CS[i]);
    Serial.print(F(" INT=GPIO"));
    Serial.println(BNO08X_INT[i]);
  }
#else
  Serial.println(F("# wiring shared: RST=PA8 SCK=PA5 MISO=PA6 MOSI=PA7 PS0=3V3 PS1=3V3"));
  Serial.println(F("# imu0: CS=PA0 INT=PB0"));
  Serial.println(F("# imu1: CS=PA1 INT=PB1"));
  Serial.println(F("# imu2: CS=PA2 INT=PB10"));
  Serial.println(F("# imu3: CS=PA3 INT=PB11"));
#endif
}

static void printDataLine(const uint8_t imuId, const Quaternion qRaw,
                          const Quaternion qRel, const EulerDeg eRel,
                          const uint8_t status) {
  Serial.print(F("I,"));
  Serial.print(imuId);
  Serial.print(F(",T,"));
  Serial.print(millis());
  Serial.print(F(",Q0,"));
  Serial.print(qRaw.x, 6);
  Serial.print(F(","));
  Serial.print(qRaw.y, 6);
  Serial.print(F(","));
  Serial.print(qRaw.z, 6);
  Serial.print(F(","));
  Serial.print(qRaw.w, 6);
  Serial.print(F(",YPR,"));
  Serial.print(eRel.yaw, 2);
  Serial.print(F(","));
  Serial.print(eRel.pitch, 2);
  Serial.print(F(","));
  Serial.print(eRel.roll, 2);
  Serial.print(F(",S,"));
  Serial.println(status);
}

static bool allImusHaveSample() {
  for (uint8_t i = 0; i < IMU_COUNT; i++) {
    if (sampleCount[i] == 0) {
      return false;
    }
  }
  return true;
}

static Quaternion jointRawQuaternionFrom(const ImuSample &a,
                                         const ImuSample &b) {
  return quatNormalize(quatMultiply(quatConjugate(a.q), b.q));
}

static Quaternion jointCalibratedQuaternion(const uint8_t jointId,
                                            const ImuSample samples[]) {
  const Quaternion qRaw =
      jointRawQuaternionFrom(samples[jointId], samples[jointId + 1]);
  return quatNormalize(quatMultiply(quatConjugate(jointZeroQ[jointId]), qRaw));
}

static Quaternion jointRawQuaternionLatest(const uint8_t jointId) {
  return quatNormalize(quatMultiply(quatConjugate(latestQ[jointId]),
                                    latestQ[jointId + 1]));
}

static void calibrateFingerZero(const bool automatic) {
  if (!allImusHaveSample()) {
    if (verboseText) {
      Serial.println(F("ERR,finger_zero_wait_samples"));
    }
    return;
  }

  for (uint8_t i = 0; i < JOINT_COUNT; i++) {
    jointZeroQ[i] = jointRawQuaternionLatest(i);
  }
  haveFingerZero = true;
  if (verboseText) {
    Serial.println(automatic ? F("# finger_zero_auto") : F("# finger_zero_set"));
  }
}

static void pushSample(const uint8_t imuId, const ImuSample &sample) {
  sampleHead[imuId] = (uint8_t)((sampleHead[imuId] + 1) % SAMPLE_RING_SIZE);
  sampleRing[imuId][sampleHead[imuId]] = sample;
  sampleRing[imuId][sampleHead[imuId]].valid = true;
  if (sampleCount[imuId] < SAMPLE_RING_SIZE) {
    sampleCount[imuId]++;
  }
}

static bool nearestSampleAt(const uint8_t imuId, const uint32_t targetUs,
                            ImuSample &out) {
  if (sampleCount[imuId] == 0) {
    return false;
  }

  bool found = false;
  uint32_t bestAbsDiff = 0xFFFFFFFFu;
  for (uint8_t n = 0; n < sampleCount[imuId]; n++) {
    const uint8_t idx =
        (uint8_t)((sampleHead[imuId] + SAMPLE_RING_SIZE - n) % SAMPLE_RING_SIZE);
    const ImuSample &candidate = sampleRing[imuId][idx];
    if (!candidate.valid) {
      continue;
    }
    const int32_t diff = (int32_t)(candidate.hostUs - targetUs);
    const uint32_t absDiff = (uint32_t)(diff < 0 ? -diff : diff);
    if (!found || absDiff < bestAbsDiff) {
      out = candidate;
      bestAbsDiff = absDiff;
      found = true;
    }
  }
  return found;
}

static void printFingerTextLine(const uint32_t nowMs, const EulerDeg mcp,
                                const EulerDeg pip, const EulerDeg dip) {
  const float mcpBend = mcp.pitch;
  const float pipBend = pip.pitch;
  const float dipBend = dip.pitch;

  Serial.print(F("F,T,"));
  Serial.print(nowMs);
  Serial.print(F(",MCP,"));
  Serial.print(mcpBend, 2);
  Serial.print(F(",PIP,"));
  Serial.print(pipBend, 2);
  Serial.print(F(",DIP,"));
  Serial.print(dipBend, 2);
  Serial.print(F(",TOTAL,"));
  Serial.print(mcpBend + pipBend + dipBend, 2);
  Serial.print(F(",MCP_YPR,"));
  Serial.print(mcp.yaw, 2);
  Serial.print(F(","));
  Serial.print(mcp.pitch, 2);
  Serial.print(F(","));
  Serial.print(mcp.roll, 2);
  Serial.print(F(",PIP_YPR,"));
  Serial.print(pip.yaw, 2);
  Serial.print(F(","));
  Serial.print(pip.pitch, 2);
  Serial.print(F(","));
  Serial.print(pip.roll, 2);
  Serial.print(F(",DIP_YPR,"));
  Serial.print(dip.yaw, 2);
  Serial.print(F(","));
  Serial.print(dip.pitch, 2);
  Serial.print(F(","));
  Serial.print(dip.roll, 2);
  Serial.println();
}

static void emitFingerFrameIfDue() {
  const uint32_t nowUs = micros();
  if ((uint32_t)(nowUs - lastFingerOutputUs) < FINGER_OUTPUT_INTERVAL_US) {
    return;
  }
  if (!allImusHaveSample()) {
    return;
  }
  if (!haveFingerZero) {
    calibrateFingerZero(true);
    return;
  }
  lastFingerOutputUs = nowUs;

  const uint32_t targetUs = nowUs - ALIGNMENT_DELAY_US;
  ImuSample aligned[IMU_COUNT];
  for (uint8_t i = 0; i < IMU_COUNT; i++) {
    if (!nearestSampleAt(i, targetUs, aligned[i])) {
      return;
    }
  }

  uint32_t minHostUs = aligned[0].hostUs;
  uint32_t maxHostUs = aligned[0].hostUs;
  for (uint8_t i = 1; i < IMU_COUNT; i++) {
    if ((int32_t)(aligned[i].hostUs - minHostUs) < 0) {
      minHostUs = aligned[i].hostUs;
    }
    if ((int32_t)(aligned[i].hostUs - maxHostUs) > 0) {
      maxHostUs = aligned[i].hostUs;
    }
  }

  const EulerDeg mcp = quaternionToEulerDeg(jointCalibratedQuaternion(0, aligned));
  const EulerDeg pip = quaternionToEulerDeg(jointCalibratedQuaternion(1, aligned));
  const EulerDeg dip = quaternionToEulerDeg(jointCalibratedQuaternion(2, aligned));
  const float skewMs = ((uint32_t)(maxHostUs - minHostUs)) / 1000.0f;

  emitFingerFrame(nowUs, targetUs, mcp.pitch, pip.pitch, dip.pitch, skewMs);
  if (verboseText) {
    printFingerTextLine(millis(), mcp, pip, dip);
  }
}

static void processSensorEvent(const uint8_t imuId,
                               const sh2_SensorValue_t &value) {
  Quaternion qRaw;
  if (!readQuaternionFromEvent(value, qRaw)) {
    return;
  }

  const uint32_t nowMs = millis();
  const uint32_t hostUs = micros();
  if (lastEventMs[imuId] != 0) {
    const uint32_t gap = nowMs - lastEventMs[imuId];
    if (gap > maxGapMs[imuId]) {
      maxGapMs[imuId] = gap;
    }
  }
  lastEventMs[imuId] = nowMs;
  samplesThisSecond[imuId]++;

  latestQ[imuId] = quatNormalize(qRaw);
  if (!haveZero[imuId]) {
    zeroQ[imuId] = latestQ[imuId];
    haveZero[imuId] = true;
  }

  ImuSample sample;
  sample.q = latestQ[imuId];
  sample.sensorUs = value.timestamp;
  sample.hostUs = hostUs;
  sample.status = value.status;
  sample.sequence = value.sequence;
  sample.valid = true;
  pushSample(imuId, sample);
  emitImuFrame(imuId, sample);

  if (!verboseText || ((nowMs - lastTextPrintMs[imuId]) < TEXT_PRINT_INTERVAL_MS)) {
    return;
  }
  lastTextPrintMs[imuId] = nowMs;

  const Quaternion qRel = quatNormalize(
      quatMultiply(quatConjugate(zeroQ[imuId]), latestQ[imuId]));
  const EulerDeg eRel = quaternionToEulerDeg(qRel);
  printDataLine(imuId, latestQ[imuId], qRel, eRel, value.status);
}

static void serviceOneImu(const uint8_t imuId) {
  if (!imuActive[imuId]) {
    return;
  }

  if (imus[imuId].wasReset()) {
    Serial.print(F("# bno085_was_reset,I,"));
    Serial.println(imuId);
    imus[imuId].enableReport(REPORT_TYPE, REPORT_INTERVAL_US);
  }

  for (uint8_t n = 0; n < SERVICE_DRAIN_LIMIT; n++) {
    if (!imus[imuId].getSensorEvent(&sensorValue[imuId])) {
      break;
    }
    processSensorEvent(imuId, sensorValue[imuId]);
  }
}

static void serviceReadyImus() {
  uint8_t mask = takeReadyMask();
  const uint32_t nowMs = millis();

  if (nowMs - lastWatchdogScanMs >= WATCHDOG_SCAN_INTERVAL_MS) {
    lastWatchdogScanMs = nowMs;
    for (uint8_t i = 0; i < IMU_COUNT; i++) {
      if (imuActive[i] && imus[i].intAsserted()) {
        mask |= (uint8_t)(1u << i);
      }
    }
  }

  for (uint8_t i = 0; i < IMU_COUNT; i++) {
    if ((mask & (uint8_t)(1u << i)) != 0) {
      serviceOneImu(i);
    }
  }
}

static void recoverStaleImusIfNeeded() {
  const uint32_t nowMs = millis();
  for (uint8_t i = 0; i < IMU_COUNT; i++) {
    if (!imuActive[i]) {
      if (nowMs - lastInitAttemptMs[i] < INACTIVE_RETRY_MS) {
        continue;
      }
      Serial.print(F("# retry_inactive,I,"));
      Serial.print(i);
      Serial.print(F(",attempt,"));
      Serial.println((uint16_t)(initAttemptCount[i] + 1));
      imus[i].close();
      imuActive[i] = initOneImu(i);
      continue;
    }

    const bool hasTimedOut =
        ((lastEventMs[i] == 0 && nowMs - lastRecoveryMs[i] > REINIT_COOLDOWN_MS) ||
         (lastEventMs[i] != 0 && nowMs - lastEventMs[i] > SAMPLE_STALE_REINIT_MS));
    const bool sawNoIntWrite = imus[i].txNoInt() > lastTxNoInt[i];
    lastTxNoInt[i] = imus[i].txNoInt();

    if ((hasTimedOut || sawNoIntWrite) &&
        nowMs - lastRecoveryMs[i] > REINIT_COOLDOWN_MS) {
      Serial.print(F("# reinit_one,I,"));
      Serial.print(i);
      Serial.print(F(",reason,"));
      Serial.println(sawNoIntWrite ? F("tx_no_int") : F("stale"));
      imus[i].close();
      imuActive[i] = initOneImu(i);
    }
  }
}

static void printStatsTextLine(const uint32_t nowMs) {
  Serial.print(F("# stats,ms,"));
  Serial.print(nowMs);
  for (uint8_t i = 0; i < IMU_COUNT; i++) {
    Serial.print(F(",I"));
    Serial.print(i);
    Serial.print(F("_samples,"));
    Serial.print(samplesThisSecond[i]);
    Serial.print(F(",I"));
    Serial.print(i);
    Serial.print(F("_max_gap_ms,"));
    Serial.print(maxGapMs[i]);
    Serial.print(F(",I"));
    Serial.print(i);
    Serial.print(F("_int,"));
    Serial.print(imus[i].intAsserted() ? 1 : 0);
    Serial.print(F(",I"));
    Serial.print(i);
    Serial.print(F("_rx,"));
    Serial.print(imus[i].rxPackets());
    Serial.print(F(",I"));
    Serial.print(i);
    Serial.print(F("_tx,"));
    Serial.print(imus[i].txPackets());
    Serial.print(F(",I"));
    Serial.print(i);
    Serial.print(F("_tx_no_int,"));
    Serial.print(imus[i].txNoInt());
    Serial.print(F(",I"));
    Serial.print(i);
    Serial.print(F("_last_len,"));
    Serial.print(imus[i].lastPacketSize());
  }
  Serial.println();
}

static void printStatsIfDue() {
  const uint32_t nowMs = millis();
  if (nowMs - lastStatsMs < STATS_INTERVAL_MS) {
    return;
  }
  lastStatsMs = nowMs;

  emitStatsFrame(nowMs);
  if (verboseText) {
    printStatsTextLine(nowMs);
  }

  for (uint8_t i = 0; i < IMU_COUNT; i++) {
    samplesThisSecond[i] = 0;
    maxGapMs[i] = 0;
  }
}

static void handleCommand(const char cmd) {
  if (cmd == 'c' || cmd == 'C') {
    for (uint8_t i = 0; i < IMU_COUNT; i++) {
      zeroQ[i] = latestQ[i];
      haveZero[i] = true;
    }
    calibrateFingerZero(false);
    Serial.println(F("# zero_set_all"));
  } else if (cmd == 'p' || cmd == 'P') {
    paused = !paused;
    Serial.print(F("# paused="));
    Serial.println(paused ? F("1") : F("0"));
  } else if (cmd == 'r' || cmd == 'R') {
    Serial.println(F("# reinit_all"));
    initState();
    initAllImus();
  } else if (cmd == 'b' || cmd == 'B') {
    binaryOutput = !binaryOutput;
    Serial.print(F("# binary="));
    Serial.println(binaryOutput ? F("1") : F("0"));
  } else if (cmd == 'v' || cmd == 'V') {
    verboseText = !verboseText;
    Serial.print(F("# verbose_text="));
    Serial.println(verboseText ? F("1") : F("0"));
  } else if (cmd == 'i' || cmd == 'I') {
    for (uint8_t i = 0; i < IMU_COUNT; i++) {
      printProductIds(i);
    }
  } else if (cmd == '?') {
    Serial.println(F("# commands: c=zero p=pause r=reinit b=binary v=verbose i=product ?=help"));
  }
}

static void handleSerialCommand() {
  while (Serial.available() > 0) {
    const char cmd = (char)Serial.read();
    if (cmd == '\r' || cmd == '\n' || cmd == ' ') {
      continue;
    }
    handleCommand(cmd);
  }
}

void setup() {
  Serial.begin(SERIAL_BAUD);
  const uint32_t serialStart = millis();
  while (!Serial && (millis() - serialStart < 3000)) {
    delay(10);
  }

  Serial.println(F("# LuxGlove BNO085 quad SPI event-driven multi-instance demo"));
  Serial.println(F("# binary protocol: magic=A5 5A version=1 type seq len payload xor"));
  printWiringSummary();
  Serial.println(F("# commands: c=zero p=pause r=reinit b=binary v=verbose i=product ?=help"));

  initState();
  holdAllChipSelectsHigh();
  beginSharedSpi();
  attachImuInterrupts();
  initAllImus();
  beginWifi();
}

void loop() {
  handleSerialCommand();
  serviceWifi();

  if (!paused) {
    serviceReadyImus();
    emitFingerFrameIfDue();
    recoverStaleImusIfNeeded();
  }

  printStatsIfDue();
}
