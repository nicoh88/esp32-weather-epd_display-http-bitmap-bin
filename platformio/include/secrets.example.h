// Vorlage fuer include/secrets.h - nur Platzhalter, wird committet.
// Einrichtung: Datei nach include/secrets.h kopieren und Werte eintragen.
// secrets.h steht in .gitignore und wird ausschliesslich von src/config.cpp eingebunden.
#pragma once
#include <Arduino.h>

// WIFI
const char *WIFI_SSID     = "ssid";
const char *WIFI_PASSWORD = "password";

// DEVICE
const char* DEVICE_NAME         = "wohnzimmer";

// MQTT
// false = keine Werte an Home Assistant senden (z. B. Display ohne HA-Sensoren)
const bool  MQTT_ENABLED        = true;
const char* MQTT_BROKER_IP      = "192.168.1.10";
const char* MQTT_USER           = "mqtt";
const char* MQTT_PASSWORD       = "secret";
const char* MQTT_TOPIC_PREFIX   = "weatherdisplay";

// URLs
const char* bitmapURL = "http://domain.tld/esp32-display-800x480-weather/weatherdata-wohnzimmer.bin";
