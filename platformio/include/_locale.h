/* Locale data declarations for esp32-weather-epd.
 * Copyright (C) 2022-2024  Luke Marzen
 * Modified 2024-2026 by nicoh88: reduced to the texts used by the bitmap
 * display (serial log, status bar, error screens).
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

#ifndef ___LOCALE_H__
#define ___LOCALE_H__

// WIFI
extern const char *TXT_WIFI_EXCELLENT;
extern const char *TXT_WIFI_GOOD;
extern const char *TXT_WIFI_FAIR;
extern const char *TXT_WIFI_WEAK;
extern const char *TXT_WIFI_NO_CONNECTION;

// MESSAGES
extern const char *TXT_LOW_BATTERY;
extern const char *TXT_NETWORK_NOT_AVAILABLE;
extern const char *TXT_WIFI_CONNECTION_FAILED;
extern const char *TXT_AWAKE_FOR;
extern const char *TXT_BATTERY_VOLTAGE;
extern const char *TXT_CONNECTING_TO;
extern const char *TXT_COULD_NOT_CONNECT_TO;
extern const char *TXT_ENTERING_DEEP_SLEEP_FOR;
extern const char *TXT_LOW_BATTERY_VOLTAGE;
extern const char *TXT_VERY_LOW_BATTERY_VOLTAGE;
extern const char *TXT_CRIT_LOW_BATTERY_VOLTAGE;
extern const char *TXT_HIBERNATING_INDEFINITELY_NOTICE;

// IMAGE DOWNLOAD ERRORS
extern const char *TXT_IMAGE_ERROR_DOWNLOAD;

#endif
