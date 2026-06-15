#pragma once

#define LUXGLOVE_WIFI_ENABLED 1
#define LUXGLOVE_WIFI_SSID "Mi-J7792G"
#define LUXGLOVE_WIFI_PASSWORD "11223344"

// Empty target IP uses subnet broadcast. Set this to the PC IP if the router
// blocks broadcast or enables client isolation.
#define LUXGLOVE_WIFI_TARGET_IP "192.168.10.11"

#define LUXGLOVE_WIFI_DATA_PORT 5011
#define LUXGLOVE_WIFI_COMMAND_PORT 5012
#define LUXGLOVE_WIFI_TX_POWER WIFI_POWER_2dBm
