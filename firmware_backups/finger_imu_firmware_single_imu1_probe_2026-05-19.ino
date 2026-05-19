#include <Arduino.h>
#include <SPI.h>
#include <Adafruit_BNO08x.h>

// LuxGlove BNO085 single-IMU bring-up demo.
// Target: STM32F103C8T6 Blue Pill + STM32duino.

#ifndef PA0
#error "This sketch expects STM32duino pin names such as PA0/PB0/PA8."
#endif

static const uint8_t BNO08X_CS = PA1;
static const uint8_t BNO08X_INT = PB1;
static const int8_t BNO08X_RESET = PA8;
static const uint8_t INACTIVE_CS_PINS[] = {PA0, PA2, PA3};

static const uint32_t SERIAL_BAUD = 115200;
static const uint32_t REPORT_INTERVAL_US = 10000; // 100 Hz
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

static Quaternion zeroQ = {1.0f, 0.0f, 0.0f, 0.0f};
static Quaternion latestQ = {1.0f, 0.0f, 0.0f, 0.0f};
static bool haveZero = false;
static bool verboseOutput = false;
static uint32_t lastNoEventMs = 0;

static void holdInactiveChipSelectsHigh() {
  for (uint8_t i = 0; i < sizeof(INACTIVE_CS_PINS); i++) {
    pinMode(INACTIVE_CS_PINS[i], OUTPUT);
    digitalWrite(INACTIVE_CS_PINS[i], HIGH);
  }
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
    return {1.0f, 0.0f, 0.0f, 0.0f};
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

static void configureReports() {
  if (!bno08x.enableReport(REPORT_TYPE, REPORT_INTERVAL_US)) {
    Serial.println(F("ERR,enable_report"));
  }
}

static void printProductIds() {
  for (int n = 0; n < bno08x.prodIds.numEntries; n++) {
    Serial.print(F("# part="));
    Serial.print(bno08x.prodIds.entry[n].swPartNumber);
    Serial.print(F(" version="));
    Serial.print(bno08x.prodIds.entry[n].swVersionMajor);
    Serial.print(F("."));
    Serial.print(bno08x.prodIds.entry[n].swVersionMinor);
    Serial.print(F("."));
    Serial.print(bno08x.prodIds.entry[n].swVersionPatch);
    Serial.print(F(" build="));
    Serial.println(bno08x.prodIds.entry[n].swBuildNumber);
  }
}

static void handleSerialCommand() {
  while (Serial.available() > 0) {
    const char cmd = (char)Serial.read();
    if (cmd == 'c' || cmd == 'C') {
      zeroQ = latestQ;
      haveZero = true;
      Serial.println(F("# zero_set"));
    } else if (cmd == 'd' || cmd == 'D') {
      verboseOutput = !verboseOutput;
      Serial.print(F("# verbose="));
      Serial.println(verboseOutput ? F("1") : F("0"));
    } else if (cmd == 'r' || cmd == 'R') {
      Serial.println(F("# reset"));
      bno08x.hardwareReset();
      delay(100);
      configureReports();
    }
  }
}

static void printDataLine(const Quaternion qRaw, const Quaternion qRel,
                          const EulerDeg eRel, const uint8_t status) {
  Serial.print(F("T,"));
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

  Serial.println(F("# LuxGlove BNO085 single SPI demo"));
  Serial.println(F("# wiring: physical IMU1 CS=PA1 INT=PB1 RST=PA8 SCK=PA5 MISO=PA6 MOSI=PA7"));
  Serial.println(F("# commands: c=zero d=verbose r=reset"));

  holdInactiveChipSelectsHigh();
  SPI.begin();

  if (!bno08x.begin_SPI(BNO08X_CS, BNO08X_INT, &SPI)) {
    Serial.println(F("ERR,bno085_not_found"));
    while (true) {
      Serial.println(F("ERR,bno085_not_found"));
      delay(1000);
    }
  }

  Serial.println(F("# bno085_found"));
  printProductIds();
  configureReports();
}

void loop() {
  handleSerialCommand();

  if (bno08x.wasReset()) {
    Serial.println(F("# bno085_was_reset"));
    configureReports();
  }

  if (!bno08x.getSensorEvent(&sensorValue)) {
    const uint32_t now = millis();
    if (now - lastNoEventMs >= 1000) {
      lastNoEventMs = now;
      Serial.println(F("# waiting_for_bno085_event"));
    }
    return;
  }

  Quaternion qRaw;
  if (!readQuaternionFromEvent(sensorValue, qRaw)) {
    return;
  }

  latestQ = quatNormalize(qRaw);
  if (!haveZero) {
    zeroQ = latestQ;
    haveZero = true;
  }

  const Quaternion qRel = quatNormalize(quatMultiply(quatConjugate(zeroQ), latestQ));
  const EulerDeg eRel = quaternionToEulerDeg(qRel);
  printDataLine(latestQ, qRel, eRel, sensorValue.status);
}
