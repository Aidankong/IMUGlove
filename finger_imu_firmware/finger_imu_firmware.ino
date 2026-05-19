#include <Arduino.h>
#include <SPI.h>
#include <Adafruit_BNO08x.h>

// LuxGlove BNO085 four-IMU SPI bring-up scanner.
// Target: STM32F103C8T6 Blue Pill + STM32duino.

#ifndef PA0
#error "This sketch expects STM32duino pin names such as PA0/PB0/PA8."
#endif

static const uint8_t IMU_COUNT = 4;
static const uint8_t BNO08X_CS[IMU_COUNT] = {PA0, PA1, PA2, PA3};
static const uint8_t BNO08X_INT[IMU_COUNT] = {PB0, PB1, PB10, PB11};
static const int8_t BNO08X_RESET = PA8;

static const uint32_t SERIAL_BAUD = 115200;
static const uint32_t REPORT_INTERVAL_US = 10000; // 100 Hz for active IMU.
static const uint32_t NO_EVENT_PRINT_MS = 1000;
static const uint32_t RESCAN_INTERVAL_MS = 0; // 0 disables automatic rescans.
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
static bool imuOnline[IMU_COUNT] = {false, false, false, false};
static bool verboseOutput = false;
static int8_t activeImu = -1;
static uint32_t lastNoEventMs = 0;
static uint32_t lastScanMs = 0;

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

static void initState() {
  for (uint8_t i = 0; i < IMU_COUNT; i++) {
    zeroQ[i] = IDENTITY_Q;
    latestQ[i] = IDENTITY_Q;
  }
}

static void holdAllChipSelectsHigh() {
  for (uint8_t i = 0; i < IMU_COUNT; i++) {
    pinMode(BNO08X_CS[i], OUTPUT);
    digitalWrite(BNO08X_CS[i], HIGH);
  }
}

static void printImuPinMap() {
  Serial.println(F("# wiring shared: RST=PA8 SCK=PA5 MISO=PA6 MOSI=PA7 PS0=3V3 PS1=3V3"));
  Serial.println(F("# imu0: CS=PA0 INT=PB0"));
  Serial.println(F("# imu1: CS=PA1 INT=PB1"));
  Serial.println(F("# imu2: CS=PA2 INT=PB10"));
  Serial.println(F("# imu3: CS=PA3 INT=PB11"));
}

static bool configureReports(const uint8_t imuId) {
  if (!bno08x.enableReport(REPORT_TYPE, REPORT_INTERVAL_US)) {
    Serial.print(F("ERR,enable_report,I,"));
    Serial.println(imuId);
    return false;
  }
  return true;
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

static bool activateImu(const uint8_t imuId, const bool printDetails) {
  if (imuId >= IMU_COUNT) {
    return false;
  }

  holdAllChipSelectsHigh();
  Serial.print(F("# activate,I,"));
  Serial.println(imuId);

  if (!bno08x.begin_SPI(BNO08X_CS[imuId], BNO08X_INT[imuId], &SPI, imuId)) {
    imuOnline[imuId] = false;
    activeImu = -1;
    Serial.print(F("ERR,bno085_not_found,I,"));
    Serial.println(imuId);
    return false;
  }

  imuOnline[imuId] = true;
  activeImu = imuId;
  lastNoEventMs = 0;

  if (printDetails) {
    Serial.print(F("# bno085_found,I,"));
    Serial.println(imuId);
    printProductIds(imuId);
  }

  configureReports(imuId);
  return true;
}

static void scanImus() {
  Serial.println(F("# scan_start"));
  const int8_t previousActive = activeImu;
  int8_t firstOnline = -1;

  for (uint8_t i = 0; i < IMU_COUNT; i++) {
    const bool ok = activateImu(i, true);
    if (ok && firstOnline < 0) {
      firstOnline = i;
    }
    delay(100);
  }

  Serial.print(F("# scan_result"));
  for (uint8_t i = 0; i < IMU_COUNT; i++) {
    Serial.print(F(",I"));
    Serial.print(i);
    Serial.print(F("="));
    Serial.print(imuOnline[i] ? F("1") : F("0"));
  }
  Serial.println();

  if (previousActive >= 0 && imuOnline[previousActive]) {
    activateImu(previousActive, false);
  } else if (firstOnline >= 0) {
    activateImu(firstOnline, false);
  } else {
    activeImu = -1;
    Serial.println(F("ERR,no_imu_online"));
  }

  lastScanMs = millis();
}

static void handleSerialCommand() {
  while (Serial.available() > 0) {
    const char cmd = (char)Serial.read();

    if (cmd >= '0' && cmd <= '3') {
      activateImu((uint8_t)(cmd - '0'), true);
    } else if (cmd == 'c' || cmd == 'C') {
      if (activeImu >= 0) {
        zeroQ[activeImu] = latestQ[activeImu];
        haveZero[activeImu] = true;
        Serial.print(F("# zero_set,I,"));
        Serial.println(activeImu);
      }
    } else if (cmd == 'd' || cmd == 'D') {
      verboseOutput = !verboseOutput;
      Serial.print(F("# verbose="));
      Serial.println(verboseOutput ? F("1") : F("0"));
    } else if (cmd == 'r' || cmd == 'R') {
      if (activeImu >= 0) {
        Serial.print(F("# reset_active,I,"));
        Serial.println(activeImu);
        activateImu((uint8_t)activeImu, true);
      }
    } else if (cmd == 's' || cmd == 'S') {
      scanImus();
    } else if (cmd == '?') {
      Serial.println(F("# commands: 0/1/2/3=activate c=zero d=verbose r=reset-active s=scan"));
    }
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

void setup() {
  Serial.begin(SERIAL_BAUD);
  const uint32_t serialStart = millis();
  while (!Serial && (millis() - serialStart < 3000)) {
    delay(10);
  }

  initState();
  holdAllChipSelectsHigh();

  Serial.println(F("# LuxGlove BNO085 four SPI scanner"));
  printImuPinMap();
  Serial.println(F("# commands: 0/1/2/3=activate c=zero d=verbose r=reset-active s=scan"));
  Serial.println(F("# note: current Adafruit BNO08x library is single-session; this firmware streams one active IMU at a time."));

  SPI.begin();
  scanImus();
}

void loop() {
  handleSerialCommand();

  if (RESCAN_INTERVAL_MS > 0 && millis() - lastScanMs >= RESCAN_INTERVAL_MS) {
    scanImus();
  }

  if (activeImu < 0) {
    static uint32_t lastNoImuMs = 0;
    if (millis() - lastNoImuMs >= 1000) {
      lastNoImuMs = millis();
      Serial.println(F("ERR,no_active_imu"));
    }
    return;
  }

  const uint8_t imuId = (uint8_t)activeImu;

  if (bno08x.wasReset()) {
    Serial.print(F("# bno085_was_reset,I,"));
    Serial.println(imuId);
    configureReports(imuId);
  }

  if (!bno08x.getSensorEvent(&sensorValue)) {
    const uint32_t now = millis();
    if (now - lastNoEventMs >= NO_EVENT_PRINT_MS) {
      lastNoEventMs = now;
      Serial.print(F("# waiting_for_bno085_event,I,"));
      Serial.println(imuId);
    }
    return;
  }

  Quaternion qRaw;
  if (!readQuaternionFromEvent(sensorValue, qRaw)) {
    return;
  }

  latestQ[imuId] = quatNormalize(qRaw);
  if (!haveZero[imuId]) {
    zeroQ[imuId] = latestQ[imuId];
    haveZero[imuId] = true;
  }

  const Quaternion qRel =
      quatNormalize(quatMultiply(quatConjugate(zeroQ[imuId]), latestQ[imuId]));
  const EulerDeg eRel = quaternionToEulerDeg(qRel);
  printDataLine(imuId, latestQ[imuId], qRel, eRel, sensorValue.status);
}
