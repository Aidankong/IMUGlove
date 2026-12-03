#ifndef LUX_BNO08X_MULTI_H
#define LUX_BNO08X_MULTI_H

#include <Arduino.h>
#include <SPI.h>

#include "sh2.h"
#include "sh2_SensorValue.h"
#include "sh2_err.h"

class LuxBNO08xMulti;

struct LuxBNO08xHalContext {
  sh2_Hal_t hal;
  LuxBNO08xMulti *owner;
};

class LuxBNO08xMulti {
public:
  LuxBNO08xMulti();

  bool beginSPI(uint8_t instanceId, uint8_t csPin, uint8_t intPin,
                int8_t resetPin, SPIClass *spi = &SPI,
                bool resetDevice = false);
  void close();
  bool enableReport(sh2_SensorId_t sensorId, uint32_t intervalUs);
  bool getSensorEvent(sh2_SensorValue_t *value);
  bool wasReset();
  void hardwareReset();
  uint8_t instanceId() const { return _instanceId; }
  uint8_t intPin() const { return _intPin; }
  bool intAsserted() const { return digitalRead(_intPin) == LOW; }
  uint32_t rxPackets() const { return _rxPackets; }
  uint32_t txPackets() const { return _txPackets; }
  uint32_t txNoInt() const { return _txNoInt; }
  uint16_t lastPacketSize() const { return _lastPacketSize; }

  sh2_ProductIds_t prodIds;

private:
  friend int luxSpiHalOpen(sh2_Hal_t *self);
  friend void luxSpiHalClose(sh2_Hal_t *self);
  friend int luxSpiHalRead(sh2_Hal_t *self, uint8_t *pBuffer, unsigned len,
                           uint32_t *tUs);
  friend int luxSpiHalWrite(sh2_Hal_t *self, uint8_t *pBuffer, unsigned len);
  friend uint32_t luxHalGetTimeUs(sh2_Hal_t *self);
  friend void luxHalCallback(void *cookie, sh2_AsyncEvent_t *event);
  friend void luxSensorHandler(void *cookie, sh2_SensorEvent_t *event);

  bool initSh2();
  bool waitForInt(uint32_t timeoutMs) const;
  void selectSh2() const;
  bool spiRead(uint8_t *buffer, uint16_t len, uint8_t fill = 0x00);
  bool spiWrite(const uint8_t *buffer, uint16_t len);

  LuxBNO08xHalContext _halContext;
  SPIClass *_spi;
  uint8_t _instanceId;
  uint8_t _csPin;
  uint8_t _intPin;
  int8_t _resetPin;
  bool _resetOccurred;
  bool _opened;
  sh2_SensorValue_t *_sensorValue;
  volatile uint32_t _rxPackets;
  volatile uint32_t _txPackets;
  volatile uint32_t _txNoInt;
  volatile uint16_t _lastPacketSize;
};

#endif
