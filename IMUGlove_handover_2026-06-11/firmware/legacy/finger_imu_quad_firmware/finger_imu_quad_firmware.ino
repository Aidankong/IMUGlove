#include <Arduino.h>
#include <SPI.h>
#include <Adafruit_BNO08x.h>
#include "sh2.h"

// LuxGlove BNO085 four-IMU shared-SPI bring-up.
// Target: STM32F103C8T6 Blue Pill + STM32duino.
//
// The current Adafruit BNO08x Arduino library keeps one SH2/SPI session in
// static state. This bring-up firmware therefore reads IMU0..IMU3 in
// alternating windows instead of maintaining four continuous sessions.

#ifndef PA0
#error "This sketch expects STM32duino pin names such as PA0/PB0/PA8."
#endif

static const uint8_t IMU_COUNT = 4;
static const uint8_t BNO08X_CS[IMU_COUNT] = {PA0, PA1, PA2, PA3};
static const uint8_t BNO08X_INT[IMU_COUNT] = {PB0, PB1, PB10, PB11};
static const uint8_t ALL_CS_PINS[] = {PA0, PA1, PA2, PA3};
static const int8_t BNO08X_RESET = PA8;

static const uint32_t SERIAL_BAUD = 115200;
static const uint32_t REPORT_INTERVAL_US = 10000; // 100 Hz while selected.
static const uint32_t READ_WINDOW_MS = 800;
static const uint32_t WAIT_EVENT_MS = 500;
static const uint8_t SAMPLE_TARGET = 20;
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

Adafruit_BNO08x bno08x(BNO08X_RESET);
sh2_SensorValue_t sensorValue;

static Quaternion zeroQ[IMU_COUNT];
static Quaternion latestQ[IMU_COUNT];
static bool haveZero[IMU_COUNT] = {false, false, false, false};
static bool verboseOutput = false;
static bool paused = false;
static bool sh2SessionOpen = false;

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
  for (uint8_t i = 0; i < sizeof(ALL_CS_PINS) / sizeof(ALL_CS_PINS[0]); i++) {
    pinMode(ALL_CS_PINS[i], OUTPUT);
    digitalWrite(ALL_CS_PINS[i], HIGH);
  }
}

static void initState() {
  for (uint8_t i = 0; i < IMU_COUNT; i++) {
    zeroQ[i] = IDENTITY_Q;
    latestQ[i] = IDENTITY_Q;
    haveZero[i] = false;
  }
}

static bool configureReports(const uint8_t imuId) {
  if (!bno08x.enableReport(REPORT_TYPE, REPORT_INTERVAL_US)) {
    Serial.print(F("ERR,enable_report,I,"));
    Serial.println(imuId);
    return false;
  }
  return true;
}

static void closeActiveSession() {
  if (!sh2SessionOpen) {
    return;
  }

  sh2_close();
  sh2SessionOpen = false;
  delay(10);
}

static void printProductIds(const uint8_t imuId) {
  for (int n = 0; n < bno08x.prodIds.numEntries; n++) {
    Serial.print(F("# product,I,"));
    Serial.print(imuId);
    Serial.print(F(",part,"));
    Serial.print(bno08x.prodIds.entry[n].swPartNumber);
    Serial.print(F(",version,"));
    Serial.print(bno08x.prodIds.entry[n].swVersionMajor);
    Serial.print(F("."));
    Serial.print(bno08x.prodIds.entry[n].swVersionMinor);
    Serial.print(F("."));
    Serial.print(bno08x.prodIds.entry[n].swVersionPatch);
    Serial.print(F(",build,"));
    Serial.println(bno08x.prodIds.entry[n].swBuildNumber);
  }
}

static bool activateImu(const uint8_t imuId) {
  if (imuId >= IMU_COUNT) {
    return false;
  }

  closeActiveSession();
  holdAllChipSelectsHigh();
  delay(2);

  Serial.print(F("# activate,I,"));
  Serial.println(imuId);

  if (!bno08x.begin_SPI(BNO08X_CS[imuId], BNO08X_INT[imuId], &SPI)) {
    sh2_close();
    sh2SessionOpen = false;
    Serial.print(F("ERR,bno085_not_found,I,"));
    Serial.println(imuId);
    return false;
  }

  sh2SessionOpen = true;
  Serial.print(F("# bno085_found,I,"));
  Serial.println(imuId);
  printProductIds(imuId);
  return configureReports(imuId);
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
  Serial.print(status);

  if (verboseOutput) {
    Serial.print(F(",QR,"));
    Serial.print(qRel.x, 6);
    Serial.print(F(","));
    Serial.print(qRel.y, 6);
    Serial.print(F(","));
    Serial.print(qRel.z, 6);
    Serial.print(F(","));
    Serial.print(qRel.w, 6);
  }
  Serial.println();
}

static bool readAndPrintOneEvent(const uint8_t imuId) {
  if (bno08x.wasReset()) {
    Serial.print(F("# bno085_was_reset,I,"));
    Serial.println(imuId);
    configureReports(imuId);
  }

  if (!bno08x.getSensorEvent(&sensorValue)) {
    return false;
  }

  Quaternion qRaw;
  if (!readQuaternionFromEvent(sensorValue, qRaw)) {
    return false;
  }

  latestQ[imuId] = quatNormalize(qRaw);
  if (!haveZero[imuId]) {
    zeroQ[imuId] = latestQ[imuId];
    haveZero[imuId] = true;
  }

  const Quaternion qRel = quatNormalize(
      quatMultiply(quatConjugate(zeroQ[imuId]), latestQ[imuId]));
  const EulerDeg eRel = quaternionToEulerDeg(qRel);
  printDataLine(imuId, latestQ[imuId], qRel, eRel, sensorValue.status);
  return true;
}

static void streamImuWindow(const uint8_t imuId) {
  if (!activateImu(imuId)) {
    return;
  }

  uint8_t samples = 0;
  const uint32_t startMs = millis();
  uint32_t lastWaitingMs = 0;

  while (samples < SAMPLE_TARGET && millis() - startMs < READ_WINDOW_MS) {
    if (readAndPrintOneEvent(imuId)) {
      samples++;
      continue;
    }

    const uint32_t now = millis();
    if (now - startMs >= WAIT_EVENT_MS && now - lastWaitingMs >= 1000) {
      lastWaitingMs = now;
      Serial.print(F("# waiting_for_bno085_event,I,"));
      Serial.println(imuId);
    }
    delay(1);
  }

  Serial.print(F("# window_done,I,"));
  Serial.print(imuId);
  Serial.print(F(",samples,"));
  Serial.println(samples);
  closeActiveSession();
}

static void handleSerialCommand() {
  while (Serial.available() > 0) {
    const char cmd = (char)Serial.read();

    if (cmd >= '0' && cmd <= '3') {
      streamImuWindow((uint8_t)(cmd - '0'));
    } else if (cmd == 'c' || cmd == 'C') {
      for (uint8_t i = 0; i < IMU_COUNT; i++) {
        zeroQ[i] = latestQ[i];
        haveZero[i] = true;
      }
      Serial.println(F("# zero_set_all"));
    } else if (cmd == 'd' || cmd == 'D') {
      verboseOutput = !verboseOutput;
      Serial.print(F("# verbose="));
      Serial.println(verboseOutput ? F("1") : F("0"));
    } else if (cmd == 'p' || cmd == 'P') {
      paused = !paused;
      Serial.print(F("# paused="));
      Serial.println(paused ? F("1") : F("0"));
    } else if (cmd == '?') {
      Serial.println(F("# commands: 0/1/2/3=read-one-window c=zero d=verbose p=pause"));
    }
  }
}

void setup() {
  Serial.begin(SERIAL_BAUD);
  const uint32_t serialStart = millis();
  while (!Serial && (millis() - serialStart < 3000)) {
    delay(10);
  }

  initState();
  holdAllChipSelectsHigh();

  Serial.println(F("# LuxGlove BNO085 quad SPI alternating demo"));
  Serial.println(F("# wiring shared: RST=PA8 SCK=PA5 MISO=PA6 MOSI=PA7 PS0=3V3 PS1=3V3"));
  Serial.println(F("# imu0: CS=PA0 INT=PB0"));
  Serial.println(F("# imu1: CS=PA1 INT=PB1"));
  Serial.println(F("# imu2: CS=PA2 INT=PB10"));
  Serial.println(F("# imu3: CS=PA3 INT=PB11"));
  Serial.println(F("# commands: 0/1/2/3=read-one-window c=zero d=verbose p=pause"));
  Serial.println(F("# note: this firmware alternates sessions because the Adafruit BNO08x Arduino library is single-session."));

  SPI.begin();
  delay(1000);
}

void loop() {
  handleSerialCommand();

  if (paused) {
    delay(20);
    return;
  }

  streamImuWindow(0);
  streamImuWindow(1);
  streamImuWindow(2);
  streamImuWindow(3);
}
