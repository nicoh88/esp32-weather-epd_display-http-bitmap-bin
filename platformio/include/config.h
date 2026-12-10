/* Configuration option declarations for esp32-weather-epd.
 * Copyright (C) 2022-2024  Luke Marzen
 * Modified 2024-2026 by nicoh88: reduced to the options used by the bitmap
 * display.
 *
 * This program is free software: you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation, either version 3 of the License, or
 * (at your option) any later version.
 *
 * This program is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU General Public License for more details.
 *
 * You should have received a copy of the GNU General Public License
 * along with this program.  If not, see <https://www.gnu.org/licenses/>.
 */

#ifndef __CONFIG_H__
#define __CONFIG_H__

#include <cstdint>
#include <Arduino.h>

// E-PAPER DRIVER BOARD
// Uncomment the macro that identifies your driver board hardware.
// The panel (Good Display GDEY075T7, 4 gray levels) is set in renderer.h.
#define DRIVER_DESPI_C02
// #define DRIVER_WAVESHARE

// LOCALE
// Language of the status bar, error screens and serial log.
//   German (Germany)                de_DE
//   English (United Kingdom)        en_GB
//   English (United States)         en_US
//   Estonian (Estonia)              et_EE
//   Finnish (Finland)               fi_FI
//   French (France)                 fr_FR
//   Italiano (Italy)                it_IT
//   Dutch (Belgium)                 nl_BE
//   Portuguese (Brazil)             pt_BR
#define LOCALE de_DE

// FONT
// Font of the status bar and error screens, see fonts/README.
#define FONT_HEADER "fonts/Roboto_Regular.h"

// STATUS BAR EXTRAS
// Extra information that can be displayed on the status bar. Set to 1 to
// enable.
#define STATUS_BAR_EXTRAS_BAT_VOLTAGE 0
#define STATUS_BAR_EXTRAS_WIFI_RSSI   0

// BATTERY MONITORING
// You may choose to power your weather display with or without a battery.
// Low power behavior can be controlled in config.cpp.
// If you wish to disable battery monitoring set this macro to 0.
#define BATTERY_MONITORING 1

// NON-VOLATILE STORAGE (NVS) NAMESPACE
#define NVS_NAMESPACE "weather_epd"

// DEBUG
//   level 0: basic status information (default)
//   level 1: additionally ADC calibration and heap usage
#define DEBUG_LEVEL 0

// Set in config.cpp
extern const uint8_t PIN_BAT_ADC;
extern const uint8_t PIN_EPD_BUSY;
extern const uint8_t PIN_EPD_CS;
extern const uint8_t PIN_EPD_RST;
extern const uint8_t PIN_EPD_DC;
extern const uint8_t PIN_EPD_SCK;
extern const uint8_t PIN_EPD_MISO;
extern const uint8_t PIN_EPD_MOSI;
extern const uint8_t PIN_EPD_PWR;
extern const unsigned long WIFI_TIMEOUT;
extern const unsigned HTTP_CLIENT_TCP_TIMEOUT;
extern const int MQTT_BROKER_PORT;
extern const long SLEEP_DURATION;
extern const uint32_t MAX_BATTERY_VOLTAGE;
extern const uint32_t LOW_BATTERY_VOLTAGE;
extern const uint32_t VERY_LOW_BATTERY_VOLTAGE;
extern const uint32_t CRIT_LOW_BATTERY_VOLTAGE;
extern const unsigned long LOW_BATTERY_SLEEP_INTERVAL;
extern const unsigned long VERY_LOW_BATTERY_SLEEP_INTERVAL;

// Set per device in secrets.h (template: secrets.example.h)
extern const char *WIFI_SSID;
extern const char *WIFI_PASSWORD;
extern const char *DEVICE_NAME;
extern const bool  MQTT_ENABLED;
extern const char *MQTT_BROKER_IP;
extern const char *MQTT_USER;
extern const char *MQTT_PASSWORD;
extern const char *MQTT_TOPIC_PREFIX;
extern const char *bitmapURL;

// CONFIG VALIDATION - DO NOT MODIFY
#if !(  defined(DRIVER_WAVESHARE) \
      ^ defined(DRIVER_DESPI_C02))
  #error Invalid configuration. Exactly one driver board must be selected.
#endif

#endif
