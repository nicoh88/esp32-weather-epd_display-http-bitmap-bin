/* Main program for esp32-weather-epd.
 * Copyright (C) 2022-2024  Luke Marzen
 * Modified 2024-2026 by nicoh88: display a pre-rendered 4-gray bitmap that is
 * downloaded via HTTP(S) and report battery values to Home Assistant via MQTT.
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
#include <HTTPClient.h>
#include <Preferences.h>
#include <PubSubClient.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>

#include "_locale.h"
#include "client_utils.h"
#include "config.h"
#include "display_utils.h"
#include "icons/icons_196x196.h"
#include "renderer.h"

static Preferences  prefs;
static WiFiClient   mqttWifiClient;
static PubSubClient mqttClient(mqttWifiClient);

/* Put the ESP32 into ultra low-power deep sleep (<11uA) for SLEEP_DURATION
 * minutes. Does not return.
 */
static void beginDeepSleep(unsigned long startTime)
{
#if DEBUG_LEVEL >= 1
  printHeapUsage();
#endif
  uint64_t sleepDuration = SLEEP_DURATION * 60ULL; // seconds
  esp_sleep_enable_timer_wakeup(sleepDuration * 1000000ULL);
  Serial.print(TXT_AWAKE_FOR);
  Serial.println(" " + String((millis() - startTime) / 1000.0, 3) + "s");
  Serial.print(TXT_ENTERING_DEEP_SLEEP_FOR);
  Serial.println(" " + String((uint32_t)sleepDuration) + "s");
  esp_deep_sleep_start();
} // end beginDeepSleep

/* Show a full-screen error, power down WiFi and display, then deep sleep.
 * Does not return.
 */
static void showErrorAndSleep(const uint8_t *icon_196x196, const String &msg,
                              unsigned long startTime)
{
  Serial.println(msg);
  killWiFi();
  initDisplay();
  do
  {
    drawError(icon_196x196, msg);
  } while (display.nextPage());
  powerOffDisplay();
  beginDeepSleep(startTime);
} // end showErrorAndSleep

/* Download the bitmap from url into a newly allocated buffer of exactly
 * expectedSize bytes. Returns nullptr on any error (HTTP error, wrong size,
 * incomplete transfer, out of memory). The caller owns the buffer.
 */
static uint8_t *downloadBitmap(const char *url, size_t expectedSize)
{
  WiFiClient       client;
  WiFiClientSecure secureClient;
  HTTPClient       http;
  http.setConnectTimeout(HTTP_CLIENT_TCP_TIMEOUT);
  http.setTimeout(HTTP_CLIENT_TCP_TIMEOUT);
  // HTTP/1.0 avoids chunked transfer encoding, so the stream contains only the
  // raw file and the server sends a Content-Length.
  http.useHTTP10(true);

  Serial.print("Downloading ");
  Serial.println(url);

  bool begun;
  if (strncmp(url, "https", 5) == 0)
  {
    secureClient.setInsecure(); // no certificate validation
    begun = http.begin(secureClient, url);
  }
  else
  {
    begun = http.begin(client, url);
  }
  if (!begun)
  {
    Serial.println("Error: invalid URL");
    return nullptr;
  }

  int httpCode = http.GET();
  if (httpCode != HTTP_CODE_OK)
  {
    Serial.printf("Error: download failed, HTTP code %d (%s)\n", httpCode,
                  http.errorToString(httpCode).c_str());
    http.end();
    return nullptr;
  }

  int contentLength = http.getSize(); // -1 if the server sends no length
  if (contentLength != -1 && contentLength != (int)expectedSize)
  {
    Serial.printf("Error: bitmap has %d bytes, expected %u\n", contentLength,
                  (unsigned)expectedSize);
    http.end();
    return nullptr;
  }

  uint8_t *data = (uint8_t *)malloc(expectedSize);
  if (data == nullptr)
  {
    Serial.printf("Error: cannot allocate %u bytes\n", (unsigned)expectedSize);
    http.end();
    return nullptr;
  }

  WiFiClient *stream = http.getStreamPtr();
  size_t received = 0;
  unsigned long lastData = millis();
  // With HTTP/1.0 the server closes the connection right after sending, so
  // keep reading as long as buffered data is left.
  while (received < expectedSize && (http.connected() || stream->available()))
  {
    size_t available = stream->available();
    if (available > 0)
    {
      received += stream->readBytes(data + received,
                                    std::min(available, expectedSize - received));
      lastData = millis();
    }
    else if (millis() - lastData > HTTP_CLIENT_TCP_TIMEOUT)
    {
      break; // transfer stalled
    }
    else
    {
      delay(1);
    }
  }
  http.end();

  if (received != expectedSize)
  {
    Serial.printf("Error: incomplete download, %u of %u bytes\n",
                  (unsigned)received, (unsigned)expectedSize);
    free(data);
    return nullptr;
  }
  Serial.printf("Download complete, %u bytes\n", (unsigned)received);
  return data;
} // end downloadBitmap

/* Connect to the MQTT broker. The client ID is <MQTT_TOPIC_PREFIX>_<DEVICE_NAME>.
 */
static bool connectMqtt()
{
  mqttClient.setServer(MQTT_BROKER_IP, MQTT_BROKER_PORT);
  String clientId = String(MQTT_TOPIC_PREFIX) + "_" + DEVICE_NAME;

  if (mqttClient.connect(clientId.c_str(), MQTT_USER, MQTT_PASSWORD))
  {
    Serial.println("MQTT connected as " + clientId);
    return true;
  }
  Serial.printf("Error: MQTT connection failed, rc=%d\n", mqttClient.state());
  return false;
} // end connectMqtt

/* Publish one retained value to <MQTT_TOPIC_PREFIX>/<DEVICE_NAME>/<name>.
 */
static void publishMqttValue(const char *name, uint32_t value)
{
  String topic = String(MQTT_TOPIC_PREFIX) + "/" + DEVICE_NAME + "/" + name;
  mqttClient.publish(topic.c_str(), String(value).c_str(), true);
} // end publishMqttValue

/* Send battery voltage (mV), battery percentage and the time the ESP32 has
 * been awake (s) to Home Assistant.
 */
static void sendMqttValues(uint32_t batteryVoltage, unsigned long startTime)
{
  uint32_t awakeSeconds = (millis() - startTime) / 1000;
  if (!connectMqtt())
  {
    return;
  }
#if BATTERY_MONITORING
  publishMqttValue("battery_voltage", batteryVoltage);
  publishMqttValue("battery_percent",
                   calcBatPercent(batteryVoltage, CRIT_LOW_BATTERY_VOLTAGE,
                                  MAX_BATTERY_VOLTAGE));
#endif
  publishMqttValue("refresh_time_seconds", awakeSeconds);
  // Give the TCP stack time to send the packets before WiFi is switched off.
  mqttClient.loop();
  delay(100);
  mqttClient.disconnect();
  Serial.println("MQTT values sent");
} // end sendMqttValues

#if BATTERY_MONITORING
/* Check the battery. On low voltage show a warning once (tracked in NVS) and
 * deep sleep for a longer interval; on critical voltage hibernate until the
 * reset button is pressed. In both cases the battery values are still sent
 * via MQTT, so Home Assistant sees the low voltage. Returns only if the
 * battery is fine.
 */
static void checkBattery(uint32_t batteryVoltage, unsigned long startTime)
{
  bool lowBat = prefs.getBool("lowBat", false);

  if (batteryVoltage > LOW_BATTERY_VOLTAGE)
  {
    if (lowBat)
    {
      prefs.putBool("lowBat", false);
    }
    return;
  }

  if (!lowBat)
  { // battery is low for the first time: show warning once
    prefs.putBool("lowBat", true);
    prefs.end();
    initDisplay();
    do
    {
      drawError(battery_alert_0deg_196x196, TXT_LOW_BATTERY);
    } while (display.nextPage());
    powerOffDisplay();
  }

  if (batteryVoltage <= CRIT_LOW_BATTERY_VOLTAGE)
  { // no wakeup timer: sleep until someone presses the RST button
    Serial.println(TXT_CRIT_LOW_BATTERY_VOLTAGE);
    Serial.println(TXT_HIBERNATING_INDEFINITELY_NOTICE);
  }
  else
  {
    unsigned long interval = batteryVoltage <= VERY_LOW_BATTERY_VOLTAGE
                             ? VERY_LOW_BATTERY_SLEEP_INTERVAL
                             : LOW_BATTERY_SLEEP_INTERVAL;
    Serial.println(batteryVoltage <= VERY_LOW_BATTERY_VOLTAGE
                   ? TXT_VERY_LOW_BATTERY_VOLTAGE : TXT_LOW_BATTERY_VOLTAGE);
    Serial.print(TXT_ENTERING_DEEP_SLEEP_FOR);
    Serial.println(" " + String(interval) + "min");
    esp_sleep_enable_timer_wakeup(interval * 60ULL * 1000000ULL);
  }

  if (MQTT_ENABLED)
  {
    int wifiRSSI = 0;
    if (startWiFi(wifiRSSI) == WL_CONNECTED)
    {
      sendMqttValues(batteryVoltage, startTime);
    }
    killWiFi();
  }
  esp_deep_sleep_start();
} // end checkBattery
#endif

/* Program entry point. Runs once per wakeup and ends in deep sleep.
 */
void setup()
{
  unsigned long startTime = millis();
  Serial.begin(115200);

#if DEBUG_LEVEL >= 1
  printHeapUsage();
#endif

  disableBuiltinLED();
  prefs.begin(NVS_NAMESPACE, false);

#if BATTERY_MONITORING
  uint32_t batteryVoltage = readBatteryVoltage();
  Serial.print(TXT_BATTERY_VOLTAGE);
  Serial.println(": " + String(batteryVoltage) + "mV");
  checkBattery(batteryVoltage, startTime);
#else
  uint32_t batteryVoltage = UINT32_MAX;
#endif
  prefs.end();

  // WIFI
  int wifiRSSI = 0;
  wl_status_t wifiStatus = startWiFi(wifiRSSI);
  if (wifiStatus != WL_CONNECTED)
  {
    showErrorAndSleep(wifi_x_196x196,
                      wifiStatus == WL_NO_SSID_AVAIL ? TXT_NETWORK_NOT_AVAILABLE
                                                     : TXT_WIFI_CONNECTION_FAILED,
                      startTime);
  }

  // DOWNLOAD BITMAP
  uint8_t *bitmap = downloadBitmap(bitmapURL, BITMAP_SIZE);
  if (bitmap == nullptr)
  {
    showErrorAndSleep(wi_cloud_down_196x196, TXT_IMAGE_ERROR_DOWNLOAD,
                      startTime);
  }

  // WiFi is only needed afterwards for MQTT; turn it off early to save power.
  if (!MQTT_ENABLED)
  {
    killWiFi();
  }

  // RENDER (full refresh)
  initDisplay();
  do
  {
    display.drawGreyPixmap(bitmap, 2, 0, 0, DISP_WIDTH, DISP_HEIGHT);
    drawStatusBar("", wifiRSSI, batteryVoltage);
  } while (display.nextPage());
  powerOffDisplay();
  free(bitmap);

  // HOME ASSISTANT
  if (MQTT_ENABLED)
  {
    sendMqttValues(batteryVoltage, startTime);
  }
  else
  {
    Serial.println("MQTT disabled (MQTT_ENABLED = false)");
  }

  killWiFi();
  beginDeepSleep(startTime);
} // end setup

/* Never reached, setup() ends in deep sleep.
 */
void loop()
{
} // end loop
