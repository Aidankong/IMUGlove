#include <Arduino.h>
#include <SPI.h>

#include "LuxBNO08xMulti.h"

// LuxGlove BNO085 four-IMU multi-instance shared-SPI demo.
// Target: STM32F103C8T6 Blue Pill + STM32duino.
//
// This firmware keeps one SH2/SHTP session per BNO085 instance. Unlike the
// alternating bring-up firmware, it does not close and reopen the device on
// every IMU switch.

#ifndef PA0
#error "This sketch expects STM32duino pin names such as PA0/PB0/PA8."
#endif

static const uint8_t IMU_COUNT = 4;
static const uint8_t BNO08X_CS[IMU_COUNT] = {PA0, PA1, PA2, PA3};
static const uint8_t BNO08X_INT[IMU_COUNT] = {PB0, PB1, PB10, PB11};
static const int8_t BNO08X_RESET = PA8;

static const uint32_t SERIAL_BAUD = 115200;
static const uint32_t REPORT_INTERVAL_US = 10000; // 100 Hz generation.
static const uint32_t PRINT_INTERVAL_MS = 50;     // 20 Hz per IMU max print.
static const uint8_t SERVICE_DRAIN_LIMIT = 4;
static const sh2_SensorId_t REPORT_TYPE = SH2_GAME_ROTATION_VECTOR;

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

LuxBNO08xMulti imus[IMU_COUNT];
sh2_SensorValue_t sensorValue[IMU_COUNT];

static Quaternion zeroQ[IMU_COUNT];
static Quaternion latestQ[IMU_COUNT];
static bool haveZero[IMU_COUNT] = {false, false, false, false};
static bool imuActive[IMU_COUNT] = {false, false, false, false};
static bool paused = false;

static uint32_t lastPrintMs[IMU_COUNT] = {0, 0, 0, 0};
static uint32_t lastEventMs[IMU_COUNT] = {0, 0, 0, 0};
static uint16_t samplesThisSecond[IMU_COUNT] = {0, 0, 0, 0};
static uint32_t maxGapMs[IMU_COUNT] = {0, 0, 0, 0};
static uint32_t lastStatsMs = 0;

static const Quaternion IDENTITY_Q = {1.0f, 0.0f, 0.0f, 0.0f};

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

static void initState() {
  for (uint8_t i = 0; i < IMU_COUNT; i++) {
    zeroQ[i] = IDENTITY_Q;
    latestQ[i] = IDENTITY_Q;
    haveZero[i] = false;
    lastPrintMs[i] = 0;
    lastEventMs[i] = 0;
    samplesThisSecond[i] = 0;
    maxGapMs[i] = 0;
  }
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
  Serial.print(F("# multi_begin,I,"));
  Serial.println(imuId);

  bool ok = imus[imuId].beginSPI(imuId, BNO08X_CS[imuId], BNO08X_INT[imuId],
                                 BNO08X_RESET, &SPI, false);
  if (!ok) {
    Serial.print(F("ERR,multi_begin_failed,I,"));
    Serial.println(imuId);
    return false;
  }

  Serial.print(F("# bno085_found,I,"));
  Serial.println(imuId);
  printProductIds(imuId);

  ok = imus[imuId].enableReport(REPORT_TYPE, REPORT_INTERVAL_US);
  if (!ok) {
    Serial.print(F("ERR,enable_report,I,"));
    Serial.println(imuId);
    return false;
  }

  Serial.print(F("# report_enabled,I,"));
  Serial.print(imuId);
  Serial.print(F(",interval_us,"));
  Serial.println(REPORT_INTERVAL_US);
  return true;
}

static void initAllImus() {
  holdAllChipSelectsHigh();
  resetAllImus();

  for (uint8_t i = 0; i < IMU_COUNT; i++) {
    imuActive[i] = initOneImu(i);
  }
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

static void processSensorEvent(const uint8_t imuId,
                               const sh2_SensorValue_t &value) {
  Quaternion qRaw;
  if (!readQuaternionFromEvent(value, qRaw)) {
    return;
  }

  const uint32_t now = millis();
  if (lastEventMs[imuId] != 0) {
    const uint32_t gap = now - lastEventMs[imuId];
    if (gap > maxGapMs[imuId]) {
      maxGapMs[imuId] = gap;
    }
  }
  lastEventMs[imuId] = now;
  samplesThisSecond[imuId]++;

  latestQ[imuId] = quatNormalize(qRaw);
  if (!haveZero[imuId]) {
    zeroQ[imuId] = latestQ[imuId];
    haveZero[imuId] = true;
  }

  if ((now - lastPrintMs[imuId]) < PRINT_INTERVAL_MS) {
    return;
  }
  lastPrintMs[imuId] = now;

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

static void printStatsIfDue() {
  const uint32_t now = millis();
  if (now - lastStatsMs < 1000) {
    return;
  }
  lastStatsMs = now;

  Serial.print(F("# stats,ms,"));
  Serial.print(now);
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
    samplesThisSecond[i] = 0;
    maxGapMs[i] = 0;
  }
  Serial.println();
}

static void handleSerialCommand() {
  while (Serial.available() > 0) {
    const char cmd = (char)Serial.read();

    if (cmd == 'c' || cmd == 'C') {
      for (uint8_t i = 0; i < IMU_COUNT; i++) {
        zeroQ[i] = latestQ[i];
        haveZero[i] = true;
      }
      Serial.println(F("# zero_set_all"));
    } else if (cmd == 'p' || cmd == 'P') {
      paused = !paused;
      Serial.print(F("# paused="));
      Serial.println(paused ? F("1") : F("0"));
    } else if (cmd == 'r' || cmd == 'R') {
      Serial.println(F("# reinit_all"));
      initState();
      initAllImus();
    } else if (cmd == '?') {
      Serial.println(F("# commands: c=zero p=pause r=reinit"));
    }
  }
}

void setup() {
  Serial.begin(SERIAL_BAUD);
  const uint32_t serialStart = millis();
  while (!Serial && (millis() - serialStart < 3000)) {
    delay(10);
  }

  Serial.println(F("# LuxGlove BNO085 quad SPI multi-instance demo"));
  Serial.println(F("# wiring shared: RST=PA8 SCK=PA5 MISO=PA6 MOSI=PA7 PS0=3V3 PS1=3V3"));
  Serial.println(F("# imu0: CS=PA0 INT=PB0"));
  Serial.println(F("# imu1: CS=PA1 INT=PB1"));
  Serial.println(F("# imu2: CS=PA2 INT=PB10"));
  Serial.println(F("# imu3: CS=PA3 INT=PB11"));
  Serial.println(F("# commands: c=zero p=pause r=reinit"));

  initState();
  holdAllChipSelectsHigh();
  SPI.begin();
  initAllImus();
}

void loop() {
  handleSerialCommand();

  if (!paused) {
    for (uint8_t i = 0; i < IMU_COUNT; i++) {
      serviceOneImu(i);
    }
  }

  printStatsIfDue();
}
