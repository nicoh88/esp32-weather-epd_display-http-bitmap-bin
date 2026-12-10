/* German locale data for esp32-weather-epd.
 * Copyright (C) 2022-2024  Luke Marzen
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

/* Special thanks to Matthias Deimbacher (deimi) for contributing this
 * translation.
 *
 * If you have any feedback or suggestions on translations, please open an issue
 * on this project's github page:
 * <https://github.com/lmarzen/esp32-weather-epd/issues>
 */

#include "_locale.h"

// WIFI
const char *TXT_WIFI_EXCELLENT     = "Hervorragend";
const char *TXT_WIFI_GOOD          = "Gut";
const char *TXT_WIFI_FAIR          = "Ausreichend";
const char *TXT_WIFI_WEAK          = "Schwach";
const char *TXT_WIFI_NO_CONNECTION = "Keine Verbindung";

// MESSAGES
// shown on the display (umlauts as Latin-1 escapes for the 8-bit fonts, \374 = ü)
const char *TXT_LOW_BATTERY = "Akku schwach";
const char *TXT_NETWORK_NOT_AVAILABLE = "Netzwerk nicht verf\374gbar";
const char *TXT_WIFI_CONNECTION_FAILED = "WLAN-Verbindung fehlgeschlagen";
// serial log only
const char *TXT_AWAKE_FOR = "Awake for";
const char *TXT_BATTERY_VOLTAGE = "Battery voltage";
const char *TXT_CONNECTING_TO = "Connecting to";
const char *TXT_COULD_NOT_CONNECT_TO = "Could not connect to";
const char *TXT_ENTERING_DEEP_SLEEP_FOR = "Entering deep sleep for";
const char *TXT_LOW_BATTERY_VOLTAGE = "Low battery voltage!";
const char *TXT_VERY_LOW_BATTERY_VOLTAGE = "Very low battery voltage!";
const char *TXT_CRIT_LOW_BATTERY_VOLTAGE = "Critically low battery voltage!";
const char *TXT_HIBERNATING_INDEFINITELY_NOTICE = "Hibernating without wake time!";

// IMAGE DOWNLOAD ERRORS
const char *TXT_IMAGE_ERROR_DOWNLOAD = "Fehler: Download der Bilddatei fehlgeschlagen";
