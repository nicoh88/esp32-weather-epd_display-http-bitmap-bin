/* Configuration options for esp32-weather-epd.
 * Copyright (C) 2022-2024  Luke Marzen
 * Modified 2024-2026 by nicoh88: bitmap download, MQTT, per-device settings
 * moved to include/secrets.h.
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

#include <Arduino.h>
#include "config.h"

// PER-DEVICE SETTINGS AND CREDENTIALS
// WiFi, device name, MQTT and bitmap URL are set in include/secrets.h, which
// is not tracked by git. Copy include/secrets.example.h to get started. If
// secrets.h is missing (e.g. CI builds), the placeholders of the example are
// used.
#if __has_include("secrets.h")
#include "secrets.h"
#else
#warning "include/secrets.h missing - building with placeholders from secrets.example.h"
#include "secrets.example.h"
#endif

// PINS
// The configuration below is intended for use with the project's official
// wiring diagrams using the FireBeetle 2 ESP32-E microcontroller board.
//
// Note: LED_BUILTIN pin will be disabled to reduce power draw. Refer to your
//       board's pinout to ensure you avoid using a pin with this shared
//       functionality.
//
// ADC pin used to measure battery voltage
const uint8_t PIN_BAT_ADC  = A2; // A0 for micro-usb firebeetle
// Pins for E-Paper Driver Board
const uint8_t PIN_EPD_BUSY = 14; // 5 for micro-usb firebeetle
const uint8_t PIN_EPD_CS   = 13;
const uint8_t PIN_EPD_RST  = 21;
const uint8_t PIN_EPD_DC   = 22;
const uint8_t PIN_EPD_SCK  = 18;
const uint8_t PIN_EPD_MISO = 19; // Master-In Slave-Out not used, as no data from display
const uint8_t PIN_EPD_MOSI = 23;
const uint8_t PIN_EPD_PWR  = 26; // Irrelevant if directly connected to 3.3V

// WIFI
const unsigned long WIFI_TIMEOUT = 10000; // ms, WiFi connection timeout.

// HTTP
// Connect and read timeout for the bitmap download.
const unsigned HTTP_CLIENT_TCP_TIMEOUT = 10000; // ms

// MQTT
const int MQTT_BROKER_PORT = 1883;

// SLEEP
// Deep sleep duration in minutes between two updates. Not aligned to the clock
// (there is no NTP time sync), the next update starts SLEEP_DURATION minutes
// after the ESP32 went to sleep.
const long SLEEP_DURATION = 15;

// BATTERY
// To protect the battery upon LOW_BATTERY_VOLTAGE, the display will cease to
// update until battery is charged again. The ESP32 will deep-sleep (consuming
// < 11uA), waking briefly check the voltage at the corresponding interval (in
// minutes). Once the battery voltage has fallen to CRIT_LOW_BATTERY_VOLTAGE,
// the esp32 will hibernate and a manual press of the reset (RST) button to
// begin operating again.
const uint32_t MAX_BATTERY_VOLTAGE      = 4200; // (millivolts)
const uint32_t LOW_BATTERY_VOLTAGE      = 3200; // (millivolts)
const uint32_t VERY_LOW_BATTERY_VOLTAGE = 3100; // (millivolts)
const uint32_t CRIT_LOW_BATTERY_VOLTAGE = 3000; // (millivolts)
const unsigned long LOW_BATTERY_SLEEP_INTERVAL      = 30;  // (minutes)
const unsigned long VERY_LOW_BATTERY_SLEEP_INTERVAL = 120; // (minutes)
