// Template for include/secrets.h - placeholders only, tracked by git.
// Setup: copy this file to include/secrets.h and fill in your values.
// secrets.h is listed in .gitignore and included only by src/config.cpp.
#pragma once
#include <Arduino.h>

// WIFI
const char *WIFI_SSID     = "ssid";
const char *WIFI_PASSWORD = "password";

// DEVICE
// Used in the MQTT client ID and topics: <MQTT_TOPIC_PREFIX>/<DEVICE_NAME>/...
const char *DEVICE_NAME = "wohnzimmer";

// MQTT
// false = do not send values to Home Assistant (e.g. display without HA sensors)
const bool  MQTT_ENABLED      = true;
const char *MQTT_BROKER_IP    = "192.168.1.10";
const char *MQTT_USER         = "mqtt";
const char *MQTT_PASSWORD     = "secret";
const char *MQTT_TOPIC_PREFIX = "weatherdisplay";

// BITMAP
// Raw 800x480 bitmap, 2 bits per pixel (4 gray levels), exactly 96000 bytes.
// http:// or https:// (https without certificate validation).
const char *bitmapURL = "http://domain.tld/esp32-display-800x480-weather/weatherdata-wohnzimmer.bin";
