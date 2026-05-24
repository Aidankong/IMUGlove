#include "LuxBNO08xMulti.h"

static constexpr uint32_t BNO08X_SPI_HZ = 1000000;

int luxSpiHalOpen(sh2_Hal_t *self);
void luxSpiHalClose(sh2_Hal_t *self);
int luxSpiHalRead(sh2_Hal_t *self, uint8_t *pBuffer, unsigned len,
                  uint32_t *tUs);
int luxSpiHalWrite(sh2_Hal_t *self, uint8_t *pBuffer, unsigned len);
uint32_t luxHalGetTimeUs(sh2_Hal_t *self);
void luxHalCallback(void *cookie, sh2_AsyncEvent_t *event);
void luxSensorHandler(void *cookie, sh2_SensorEvent_t *event);

static LuxBNO08xHalContext *ctxFromHal(sh2_Hal_t *self) {
  return reinterpret_cast<LuxBNO08xHalContext *>(self);
}

LuxBNO08xMulti::LuxBNO08xMulti()
    : _spi(&SPI), _instanceId(0), _csPin(0), _intPin(0), _resetPin(-1),
      _resetOccurred(false), _opened(false), _sensorValue(nullptr), _rxPackets(0),
      _txPackets(0), _txNoInt(0), _lastPacketSize(0) {
  memset(&prodIds, 0, sizeof(prodIds));
  memset(&_halContext, 0, sizeof(_halContext));
  _halContext.owner = this;
}

bool LuxBNO08xMulti::beginSPI(uint8_t instanceId, uint8_t csPin,
                              uint8_t intPin, int8_t resetPin, SPIClass *spi,
                              bool resetDevice) {
  if (instanceId >= SH2_MULTI_MAX_INSTANCES || spi == nullptr) {
    return false;
  }

  close();

  _instanceId = instanceId;
  _csPin = csPin;
  _intPin = intPin;
  _resetPin = resetPin;
  _spi = spi;
  _resetOccurred = false;
  _sensorValue = nullptr;
  _rxPackets = 0;
  _txPackets = 0;
  _txNoInt = 0;
  _lastPacketSize = 0;
  memset(&prodIds, 0, sizeof(prodIds));

  pinMode(_csPin, OUTPUT);
  digitalWrite(_csPin, HIGH);
  pinMode(_intPin, INPUT_PULLUP);

  _halContext.hal.open = luxSpiHalOpen;
  _halContext.hal.close = luxSpiHalClose;
  _halContext.hal.read = luxSpiHalRead;
  _halContext.hal.write = luxSpiHalWrite;
  _halContext.hal.getTimeUs = luxHalGetTimeUs;
  _halContext.owner = this;

  if (resetDevice) {
    hardwareReset();
  }

  _opened = initSh2();
  return _opened;
}

void LuxBNO08xMulti::close() {
  if (!_opened) {
    return;
  }

  selectSh2();
  sh2_close();
  digitalWrite(_csPin, HIGH);
  _opened = false;
  _sensorValue = nullptr;
}

bool LuxBNO08xMulti::initSh2() {
  selectSh2();

  int status = sh2_open(&_halContext.hal, luxHalCallback, this);
  if (status != SH2_OK) {
    return false;
  }

  status = sh2_setSensorCallback(luxSensorHandler, this);
  return status == SH2_OK;
}

bool LuxBNO08xMulti::enableReport(sh2_SensorId_t sensorId,
                                  uint32_t intervalUs) {
  selectSh2();

  sh2_SensorConfig_t config;
  memset(&config, 0, sizeof(config));
  config.reportInterval_us = intervalUs;

  int status = sh2_setSensorConfig(sensorId, &config);
  return status == SH2_OK;
}

bool LuxBNO08xMulti::getSensorEvent(sh2_SensorValue_t *value) {
  if (value == nullptr) {
    return false;
  }

  selectSh2();
  _sensorValue = value;
  value->timestamp = 0;

  sh2_service();

  if (value->timestamp == 0 && value->sensorId != SH2_GYRO_INTEGRATED_RV) {
    return false;
  }
  return true;
}

bool LuxBNO08xMulti::wasReset() {
  bool occurred = _resetOccurred;
  _resetOccurred = false;
  return occurred;
}

void LuxBNO08xMulti::hardwareReset() {
  if (_resetPin < 0) {
    return;
  }

  pinMode(_resetPin, OUTPUT);
  digitalWrite(_resetPin, HIGH);
  delay(10);
  digitalWrite(_resetPin, LOW);
  delay(10);
  digitalWrite(_resetPin, HIGH);
  delay(250);
}

bool LuxBNO08xMulti::waitForInt(uint32_t timeoutMs) const {
  const uint32_t start = millis();
  do {
    if (digitalRead(_intPin) == LOW) {
      return true;
    }
    yield();
  } while ((millis() - start) < timeoutMs);

  return digitalRead(_intPin) == LOW;
}

void LuxBNO08xMulti::selectSh2() const { sh2_select(_instanceId); }

bool LuxBNO08xMulti::spiRead(uint8_t *buffer, uint16_t len, uint8_t fill) {
  _spi->beginTransaction(SPISettings(BNO08X_SPI_HZ, MSBFIRST, SPI_MODE3));
  digitalWrite(_csPin, LOW);
  delayMicroseconds(2);
  for (uint16_t i = 0; i < len; i++) {
    buffer[i] = _spi->transfer(fill);
  }
  digitalWrite(_csPin, HIGH);
  _spi->endTransaction();
  return true;
}

bool LuxBNO08xMulti::spiWrite(const uint8_t *buffer, uint16_t len) {
  _spi->beginTransaction(SPISettings(BNO08X_SPI_HZ, MSBFIRST, SPI_MODE3));
  digitalWrite(_csPin, LOW);
  delayMicroseconds(2);
  for (uint16_t i = 0; i < len; i++) {
    _spi->transfer(buffer[i]);
  }
  digitalWrite(_csPin, HIGH);
  _spi->endTransaction();
  return true;
}

int luxSpiHalOpen(sh2_Hal_t *self) {
  LuxBNO08xMulti *imu = ctxFromHal(self)->owner;
  return imu->waitForInt(500) ? 0 : -1;
}

void luxSpiHalClose(sh2_Hal_t *self) {
  LuxBNO08xMulti *imu = ctxFromHal(self)->owner;
  digitalWrite(imu->_csPin, HIGH);
}

int luxSpiHalRead(sh2_Hal_t *self, uint8_t *pBuffer, unsigned len,
                  uint32_t *tUs) {
  LuxBNO08xMulti *imu = ctxFromHal(self)->owner;

  if (!imu->waitForInt(0)) {
    return 0;
  }

  if (len < 4 || !imu->spiRead(pBuffer, 4)) {
    return 0;
  }

  uint16_t packetSize = (uint16_t)pBuffer[0] | ((uint16_t)pBuffer[1] << 8);
  packetSize &= ~0x8000;

  if (packetSize < 4 || packetSize > len) {
    return 0;
  }

  if (!imu->waitForInt(5)) {
    return 0;
  }

  if (!imu->spiRead(pBuffer, packetSize)) {
    return 0;
  }

  imu->_rxPackets++;
  imu->_lastPacketSize = packetSize;

  if (tUs != nullptr) {
    *tUs = micros();
  }
  return packetSize;
}

int luxSpiHalWrite(sh2_Hal_t *self, uint8_t *pBuffer, unsigned len) {
  LuxBNO08xMulti *imu = ctxFromHal(self)->owner;

  if (!imu->waitForInt(500)) {
    imu->_txNoInt++;
  }

  if (!imu->spiWrite(pBuffer, len)) {
    return 0;
  }
  imu->_txPackets++;
  return len;
}

uint32_t luxHalGetTimeUs(sh2_Hal_t *self) {
  (void)self;
  return micros();
}

void luxHalCallback(void *cookie, sh2_AsyncEvent_t *event) {
  LuxBNO08xMulti *imu = reinterpret_cast<LuxBNO08xMulti *>(cookie);
  if (event->eventId == SH2_RESET) {
    imu->_resetOccurred = true;
  }
}

void luxSensorHandler(void *cookie, sh2_SensorEvent_t *event) {
  LuxBNO08xMulti *imu = reinterpret_cast<LuxBNO08xMulti *>(cookie);
  if (imu->_sensorValue == nullptr) {
    return;
  }

  int rc = sh2_decodeSensorEvent(imu->_sensorValue, event);
  if (rc != SH2_OK) {
    imu->_sensorValue->timestamp = 0;
  }
}
