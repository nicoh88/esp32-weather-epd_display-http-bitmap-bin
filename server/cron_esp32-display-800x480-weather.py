#!/root/Scripts/py_venv_scripts/bin/python3
##!/usr/bin/python3

#######################################################
### Author: nicoh88 (https://github.com/nicoh88)     #
#######################################################

# Local Weather now from Netatmo over Home Assistant REST-API
# Forecast Weather now from WUnderground non public API
# API-Key wird 1x pro Tag (bzw. bei HTTP 401 sofort) von wunderground.com geholt
# und in cron_esp32-display-800x480-weather_weatherunderground.key zwischengespeichert


# cd ~/Scripts
# python3 -m venv py_venv_scripts
# source py_venv_scripts/bin/activate
# pip3 install ...


##############
# Bibliotheken
import logging
import time
import os
import re
import sys
import datetime
import locale
import codecs
import urllib.request
import urllib.error
import json
import pytz
import cairosvg
import requests
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

from PIL import Image
import numpy as np
import xml.etree.ElementTree as ET



###########
# Variablen

PATH = "/root/Scripts"
LOG = "log/cron_esp32-display-800x480-weather.log"
OUTPUT = "/var/www/html/esp32-display-800x480-weather/weatherdata.png"
SVG_FILE = "%s/cron_esp32-display-800x480-weather_preprocess.svg" % PATH
SVG_OUTPUT = "%s/cron_esp32-display-800x480-weather_output.svg" % PATH

WEATHER_URL_NEW = "https://api.weather.com"
WU_KEY_FILE = "%s/cron_esp32-display-800x480-weather_weatherunderground.key" % PATH
WU_KEY_MAXAGE = 86400  # Key 1x pro Tag neu von der Webseite holen
WU_PAGE = "https://www.wunderground.com/weather/de/berlin"
CITY = "Berlin, DE"
LATITUDE = "52.520008"
LONGTITUDE = "13.404954"

ROOMS = ["Bad", "Wohnzimmer"]

HOME_ASSISTANT_URL = "https://homeassistant.local:8123/api"
HOME_ASSISTANT_TOKEN = "YOUR_HOME_ASSISTANT_LONG_LIVED_ACCESS_TOKEN"
HEADERS = {
    "Authorization": f"Bearer {HOME_ASSISTANT_TOKEN}",
    "Content-Type": "application/json"
}

locale.setlocale(locale.LC_TIME, "de_DE.UTF-8") # Deutsches Zeitformat
TIME_NEXTHOUR = datetime.datetime.timestamp(datetime.datetime.now().replace(minute=0, second=0, microsecond=0)+datetime.timedelta(hours=1))



#################
# Protokollierung

logging.basicConfig(
         filename=PATH + '/' + LOG,
         level=logging.INFO,
         #level=logging.WARNING,
         format= '[%(asctime)s] {%(pathname)s:%(lineno)d} %(levelname)s - %(message)s',
         #datefmt='%H:%M:%S'
)
console = logging.StreamHandler()
console.setLevel(logging.ERROR)
logging.getLogger('').addHandler(console)
logger = logging.getLogger(__name__)
logging.info("SCRIPT START")



############
# Funktionen

def asInteger(output, id, data, addi):
        output = output.replace(id, str('%.0f%s' % (float(data), addi)))
        return(output)

def asIntegerTenOrMinusTen(output, id, data, addi):
        if float(data) <= -10 or float(data) >= 10:
                output = output.replace(id, str('%.0f%s' % (float(data), addi)))
        else:
                output = output.replace(id, str('%.1f%s' % (data, addi)))
        return(output)

def replace_daily(output, id, dataday, dataicon, datalow, datahigh, datawind, datarain, datarainint):
        output = output.replace("$D_DAYN" + id, str(dataday + "."))
        output = output.replace("$D_ICON" + id, str(dataicon))
        output = output.replace("$D_TEM_HIG" + id, str('%.0f%s' % (float(datahigh), "")))
        output = output.replace("$D_TEM_LOW" + id, str('%.0f%s' % (float(datalow), "")))
        output = output.replace("$D_WIND" + id, str('%.0f' % (float(datawind))))
        output = output.replace("$D_RAI_PER" + id, str('%.0f' % (float(datarain))))
        output = asIntegerTenOrMinusTen(output, "$D_RAI_MM" + id, datarainint, "")
        return(output)

def replace_hourly(output, id, datatime, dataicon, datarain, datarainint, datatemp, datawind):
        output = output.replace("$H_TIM" + id, str(int(datatime)))  # Uhrzeit ohne führende Nullen
        output = output.replace("$H_ICO" + id, str(dataicon))
        output = output.replace("$H_TMP" + id, str('%.0f%s' % (float(datatemp), "°")))
        output = output.replace("$H_WSP" + id, str(datawind) + " km/h")
        if datarain >= 30 or dataicon == "rain":
                output = output.replace("$H_RAI" + id, str('%.0f%s | %.1f%s' % (float(datarain), "%", float(datarainint), "")))
                output = remove_element_by_id(output, f"notRainy{id}")
        else:
                output = output.replace("$H_RAI" + id, str(""))
                output = remove_element_by_id(output, f"rainy{id}")
        return(output)

def remove_element_by_id(output, element_id):
    root = ET.fromstring(output)
    element_to_remove = root.find(f".//*[@id='{element_id}']")
    if element_to_remove is not None:
        root.remove(element_to_remove)
    return ET.tostring(root, encoding='unicode')

def icon_mapping(iconcode):
        # http://pwsdashboard.weather-template.com/documentation/wu_icons.pdf
        if iconcode in [32,34,36]:                      iconname = "clear-day"
        if iconcode in [31,33]:                         iconname = "clear-night"
        if iconcode in [28,30]:                         iconname = "partly-cloudy-day"
        if iconcode in [27,29]:                         iconname = "partly-cloudy-night"
        if iconcode in [26]:                            iconname = "cloudy"
        if iconcode in [8,9,11,12,17,35,39,40,45]:      iconname = "rain"
        if iconcode in [3,4,37,38,47]:                  iconname = "thunder"
        if iconcode in [20]:                            iconname = "fog"
        if iconcode in [15,22,23,24]:                   iconname = "wind"
        if iconcode in [5,10,13,14,16,25,41,42,43,46]:  iconname = "snow"
        if iconcode in [6,7,18]:                        iconname = "sleet"
        if iconcode in [0,1,2]:                         iconname = "hurricane"
        if iconcode in [19]:                            iconname = "dust"
        if iconcode in [21]:                            iconname = "haze"
        if iconcode in [44]:                            iconname = "n/e"
        return(iconname)

def moonicon_mapping(moonphase):
        if float(moonphase) < 3 or float(moonphase) > 97:               moonicon = "moon-0"
        if float(moonphase) > 3 and float(moonphase) <= 17:             moonicon = "moon-waxing-25"
        if float(moonphase) > 17 and float(moonphase) <= 32:            moonicon = "moon-waxing-50"
        if float(moonphase) > 32 and float(moonphase) <= 46:            moonicon = "moon-waxing-75"
        if float(moonphase) > 46 and float(moonphase) <= 53:            moonicon = "moon-100"
        if float(moonphase) > 53 and float(moonphase) <= 67:            moonicon = "moon-waning-75"
        if float(moonphase) > 67 and float(moonphase) <= 82:            moonicon = "moon-waning-50"
        if float(moonphase) > 82 and float(moonphase) <= 97:            moonicon = "moon-waning-25"
        return(moonicon)

def winddirection(windangle):
        if 0 <= float(windangle) <= 22.4:               winddirection = "N"
        elif 22.5 <= float(windangle) <= 67.4:          winddirection = "NO"
        elif 67.5 <= float(windangle) <= 112.4:         winddirection = "O"
        elif 112.5 <= float(windangle) <= 157.4:        winddirection = "SO"
        elif 157.5 <= float(windangle) <= 202.4:        winddirection = "S"
        elif 202.5 <= float(windangle) <= 247.4:        winddirection = "SW"
        elif 247.5 <= float(windangle) <= 292.4:        winddirection = "W"
        elif 292.5 <= float(windangle) <= 337.4:        winddirection = "NW"
        elif 337.5 <= float(windangle) <= 360:          winddirection = "N"
        elif float(windangle) == -1:                    winddirection = "*"
        return(winddirection)

def convert_image_to_4g(input_image_path):
    # Open an image file
    with Image.open(input_image_path) as img:
        # Ensure image has an alpha channel
        if img.mode in ('RGBA', 'LA'):
            # Create a white background image
            background = Image.new('RGBA', img.size, (255, 255, 255))
            img = Image.alpha_composite(background, img)

        # Resize the image to 800x480 if it's not the right size
        img = img.resize((800, 480), Image.LANCZOS)

        # Convert the image to grayscale (8-bit)
        img = img.convert('L')

        # Map grayscale values to 4-level grayscale
        def to_4g(val):
            if val < 64:
                return 0  # Black
            elif val < 128:
                return 1  # Dark gray
            elif val < 192:
                return 2  # Light gray
            else:
                return 3  # White

        img_np = np.array(img)
        img_4g = np.vectorize(to_4g)(img_np)
        return img_4g

def save_as_bin(img_4g, output_path):
    with open(output_path, 'wb') as f:
        for row in img_4g:
            packed_row = []
            for i in range(0, len(row), 4):
                packed_byte = (row[i] << 6) | (row[i+1] << 4) | (row[i+2] << 2) | row[i+3]
                packed_row.append(packed_byte)
            f.write(bytearray(packed_row))

def wu_key_valid(key):
    """Testet einen WU-Key gegen den current-Endpunkt."""
    url = f"{WEATHER_URL_NEW}/v1/geocode/{LATITUDE}/{LONGTITUDE}/observations/current.json?apiKey={key}&units=m&language=de-DE"
    try:
        return requests.get(url, timeout=15).status_code == 200
    except requests.RequestException:
        return False

def get_wu_key(force=False):
    """Liefert einen gültigen WU-Key. Cache-Datei max. 1 Tag alt, bei force=True sofort neu holen."""
    old = None
    if os.path.exists(WU_KEY_FILE):
        with open(WU_KEY_FILE) as f:
            old = f.read().strip() or None
        age = time.time() - os.path.getmtime(WU_KEY_FILE)
        if old and not force and age < WU_KEY_MAXAGE:
            return old

    # Die Seite liefert meist eine ~86 KB-Variante nur mit totem Key, ab und zu die ~620 KB-Vollseite
    # mit dem gültigen Key -> mehrere Versuche, Cache-Buster gegen CDN-Variante
    tested = set()
    for attempt in range(1, 11):
        candidates = []
        try:
            html = requests.get(WU_PAGE, params={"_": "%d%d" % (time.time() * 1000, attempt)},
                                headers={"User-Agent": "Mozilla/5.0"}, timeout=20).text
            candidates = sorted(set(re.findall(r'apiKey=([a-f0-9]{32})', html)))
            logging.info("KEY | Versuch %s: %s Kandidaten auf wunderground.com gefunden (%s Bytes)" % (attempt, len(candidates), len(html)))
        except requests.RequestException as e:
            logging.warning("KEY | Versuch %s: Abruf wunderground.com fehlgeschlagen: %s" % (attempt, e))

        for key in candidates:
            if key in tested:
                continue
            tested.add(key)
            if wu_key_valid(key):
                with open(WU_KEY_FILE, "w") as f:
                    f.write(key + "\n")
                os.chmod(WU_KEY_FILE, 0o600)
                if key != old:
                    logging.warning("KEY | neuer API-Key aktiv: %s..." % key[:8])
                else:
                    logging.info("KEY | API-Key unverändert gültig")
                return key
        time.sleep(3)

    if old:
        logging.warning("KEY | kein gültiger Kandidat gefunden, nutze bisherigen Key")
        os.utime(WU_KEY_FILE)  # verhindert Scraping bei jedem Lauf bis morgen bzw. nächstem 401
        return old

    logging.error("FAIL | kein gültiger wunderground API-Key verfügbar")
    sys.exit(1)

def wu_fetch(url_template, name, max_tries=5, wait=10):
    """Holt JSON von api.weather.com. url_template enthält {key}. Bei 401 wird der Key neu geholt."""
    global WEATHER_KEY_NEW
    for attempt in range(1, max_tries + 1):
        try:
            response = urllib.request.urlopen(url_template.format(key=WEATHER_KEY_NEW), timeout=20)
            data = json.loads(response.read().decode('utf-8'))
            logging.info("OK | wunderground api %s quest successfully" % name)
            return data
        except urllib.error.HTTPError as e:
            logging.warning("WARN | wunderground api %s quest not successfully - error <%s> on trial no %s" % (name, e.code, attempt))
            if e.code == 401:
                WEATHER_KEY_NEW = get_wu_key(force=True)
        except (urllib.error.URLError, TimeoutError) as e:
            logging.warning("WARN | wunderground api %s quest not successfully - %s on trial no %s" % (name, e, attempt))
        time.sleep(wait)
    logging.error("FAIL | wunderground api %s quest failed" % name)
    sys.exit(1)

def get_sensor_state(sensor_id):
    url = f"{HOME_ASSISTANT_URL}/states/{sensor_id}"
    try:
        response = requests.get(url, headers=HEADERS, verify=False, timeout=20)  # `verify=False` ignoriert das SSL-Zertifikat
        response.raise_for_status()  # Hebt HTTP-Fehler hervor (4xx, 5xx)
        data = response.json()
        return data.get("state")
    except requests.RequestException as e:
        logging.error(f"Fehler bei der Anfrage an Home Assistant API: {e}")
        return None

def get_midnight_utc_timestamp():
    """Gibt den Unix-Timestamp von Mitternacht in der Zeitzone 'Europe/Berlin' in UTC zurück."""
    local_tz = pytz.timezone("Europe/Berlin")
    now = datetime.datetime.now(local_tz)
    local_midnight = local_tz.localize(datetime.datetime(now.year, now.month, now.day, 0, 0, 0))
    midnight_utc = local_midnight.astimezone(pytz.utc)
    return midnight_utc.isoformat()

def get_sensor_min_max_since_midnight(sensor_id):
    """Ruft den maximalen und minimalen Wert eines Sensors seit Mitternacht ab."""
    midnight_timestamp = get_midnight_utc_timestamp()
    url = f"{HOME_ASSISTANT_URL}/history/period/{midnight_timestamp}?filter_entity_id={sensor_id}"
    try:
        response = requests.get(url, headers=HEADERS, verify=False, timeout=20)  # `verify=False` ignoriert das SSL-Zertifikat
        response.raise_for_status()
        data = response.json()

        if not data or not isinstance(data[0], list):
            logging.error(f"Keine historischen Daten für {sensor_id} gefunden.")
            return None, None

        sensor_values = [
            float(entry["state"]) for entry in data[0]
            if isinstance(entry.get("state"), str) and entry["state"].replace('.', '', 1).replace('-', '', 1).isdigit()
        ]
        if not sensor_values:
            logging.error(f"Keine gültigen numerischen Werte für {sensor_id} vorhanden.")
            return None, None

        return min(sensor_values), max(sensor_values)
    except requests.RequestException as e:
        logging.error(f"Fehler bei der Abfrage der historischen Daten für {sensor_id}: {e}")
        return None, None



#####################################################################
# Local Weather from Home Assistant REST-API über Netatmo-Integration

###########
### Outdoor
weatherdata_now_temp = get_sensor_state("sensor.netatmo_garten_temperatur")
weatherdata_now_temp_min, weatherdata_now_temp_max = get_sensor_min_max_since_midnight("sensor.netatmo_garten_temperatur")
weatherdata_now_humi = get_sensor_state("sensor.netatmo_garten_luftfeuchtigkeit")
weatherdata_now_humi_min, weatherdata_now_humi_max = get_sensor_min_max_since_midnight("sensor.netatmo_garten_luftfeuchtigkeit")

weatherdata_now_windangle = get_sensor_state("sensor.netatmo_garten_windmesser_windwinkel")
weatherdata_now_windspeed = get_sensor_state("sensor.netatmo_garten_windmesser_windgeschwindigkeit")
weatherdata_now_windgust = get_sensor_state("sensor.netatmo_garten_windmesser_boenstarke")
weatherdata_now_winddirection = winddirection(weatherdata_now_windangle)

# Heute, also seit Mitternacht, nicht die letzten 24 Stunden. Alle anderen max. / min. Werte sind auch nur seit Mitternacht
weatherdata_now_rain = get_sensor_state("sensor.netatmo_garten_niederschlagsmesser_niederschlagsmenge_heute")

logging.info("- weatherdata_now | garden temperature: %s" % (weatherdata_now_temp))
logging.info("- weatherdata_now | garden temperature min: %s" % (weatherdata_now_temp_min))
logging.info("- weatherdata_now | garden temperature max: %s" % (weatherdata_now_temp_max))
logging.info("- weatherdata_now | garden humidity: %s" % (weatherdata_now_humi))
logging.info("- weatherdata_now | garden humidity min: %s" % (weatherdata_now_humi_min))
logging.info("- weatherdata_now | garden humidity max: %s" % (weatherdata_now_humi_max))
logging.info("- weatherdata_now | garden rain: %s" % (weatherdata_now_rain))
logging.info("- weatherdata_now | garden windspeed: %s" % (weatherdata_now_windspeed))
logging.info("- weatherdata_now | garden windgust: %s" % (weatherdata_now_windgust))
logging.info("- weatherdata_now | garden winddirection: %s" % (weatherdata_now_winddirection))


##########
### Indoor
weatherdata_now_livingr_temp = get_sensor_state("sensor.netatmo_wohnzimmer_temperatur")
weatherdata_now_livingr_temp_min, weatherdata_now_livingr_temp_max = get_sensor_min_max_since_midnight("sensor.netatmo_wohnzimmer_temperatur")

weatherdata_now_livingr_humi = get_sensor_state("sensor.netatmo_wohnzimmer_luftfeuchtigkeit")
weatherdata_now_livingr_humi_min, weatherdata_now_livingr_humi_max = get_sensor_min_max_since_midnight("sensor.netatmo_wohnzimmer_luftfeuchtigkeit")

weatherdata_now_livingr_co2 = get_sensor_state("sensor.netatmo_wohnzimmer_kohlendioxid")
weatherdata_now_livingr_co2_min, weatherdata_now_livingr_co2_max = get_sensor_min_max_since_midnight("sensor.netatmo_wohnzimmer_kohlendioxid")

weatherdata_now_livingr_noise = get_sensor_state("sensor.netatmo_wohnzimmer_larm")
weatherdata_now_livingr_noise_min, weatherdata_now_livingr_noise_max = get_sensor_min_max_since_midnight("sensor.netatmo_wohnzimmer_larm")

logging.info("- weatherdata_now | livingroom temperature: %s" % (weatherdata_now_livingr_temp))
logging.info("- weatherdata_now | livingroom temperature min: %s" % (weatherdata_now_livingr_temp_min))
logging.info("- weatherdata_now | livingroom temperature max: %s" % (weatherdata_now_livingr_temp_max))
logging.info("- weatherdata_now | livingroom humidity: %s" % (weatherdata_now_livingr_humi))
logging.info("- weatherdata_now | livingroom humidity min: %s" % (weatherdata_now_livingr_humi_min))
logging.info("- weatherdata_now | livingroom humidity max: %s" % (weatherdata_now_livingr_humi_max))
logging.info("- weatherdata_now | livingroom co2: %s" % (weatherdata_now_livingr_co2))
logging.info("- weatherdata_now | livingroom co2 min: %s" % (weatherdata_now_livingr_co2_min))
logging.info("- weatherdata_now | livingroom co2 max: %s" % (weatherdata_now_livingr_co2_max))
logging.info("- weatherdata_now | livingroom noise: %s" % (weatherdata_now_livingr_noise))
logging.info("- weatherdata_now | livingroom noise min: %s" % (weatherdata_now_livingr_noise_min))
logging.info("- weatherdata_now | livingroom noise max: %s" % (weatherdata_now_livingr_noise_max))

weatherdata_now_bathr_temp = get_sensor_state("sensor.klimasensor_bad_temperature")
weatherdata_now_bathr_temp_min, weatherdata_now_bathr_temp_max = get_sensor_min_max_since_midnight("sensor.klimasensor_bad_temperature")
weatherdata_now_bathr_humi = get_sensor_state("sensor.klimasensor_bad_humidity")
weatherdata_now_bathr_humi_min, weatherdata_now_bathr_humi_max = get_sensor_min_max_since_midnight("sensor.klimasensor_bad_humidity")

logging.info("- weatherdata_now | bathroom temperature: %s" % (weatherdata_now_bathr_temp))
logging.info("- weatherdata_now | bathroom temperature min: %s" % (weatherdata_now_bathr_temp_min))
logging.info("- weatherdata_now | bathroom temperature max: %s" % (weatherdata_now_bathr_temp_max))
logging.info("- weatherdata_now | bathroom humidity: %s" % (weatherdata_now_bathr_humi))
logging.info("- weatherdata_now | bathroom humidity min: %s" % (weatherdata_now_bathr_humi_min))
logging.info("- weatherdata_now | bathroom humidity max: %s" % (weatherdata_now_bathr_humi_max))



##########################
# API-Abfrage WUNDERGROUND

WEATHER_KEY_NEW = get_wu_key()

## Current
## https://api.weather.com/v1/geocode/52.52/13.40/observations/current.json?apiKey=KEY&units=m&language=de-DE
parsed_apidata_current = wu_fetch(
        "%s/v1/geocode/%s/%s/observations/current.json?apiKey={key}&units=m&language=de-DE" %
        (WEATHER_URL_NEW, LATITUDE, LONGTITUDE), "current")

weatherdata_now_text = parsed_apidata_current['observation']['phrase_32char'][:20] + (parsed_apidata_current['observation']['phrase_32char'][20:] and '...')
weatherdata_now_iconcode = parsed_apidata_current['observation']['icon_code']
weatherdata_now_icon = icon_mapping(weatherdata_now_iconcode)

logging.info("- weatherdata_now | summary: %s" % (weatherdata_now_text))
logging.info("- weatherdata_now | iconcode: %s" % (weatherdata_now_iconcode))
logging.info("- weatherdata_now | icon: %s" % (weatherdata_now_icon))


## Astro
## https://api.weather.com/v2/astro?apiKey=KEY&geocode=52.52,13.40&days=1&date=20190815&format=json
parsed_apidata_astro = wu_fetch(
        "%s/v2/astro?apiKey={key}&geocode=%s,%s&days=1&date=%s&format=json" %
        (WEATHER_URL_NEW, LATITUDE, LONGTITUDE, datetime.datetime.now().strftime("%Y%m%d")), "astro")

astronomy_today_sunrise_json_utc = parsed_apidata_astro['astroData'][0]['sun']['riseSet']['riseUTC']
astronomy_today_sunset_json_utc = parsed_apidata_astro['astroData'][0]['sun']['riseSet']['setUTC']
astronomy_today_sunrise = pytz.utc.localize(datetime.datetime.strptime(astronomy_today_sunrise_json_utc, '%Y-%m-%dT%H:%M:%S.%fZ')).astimezone(pytz.timezone('Europe/Berlin')).strftime("%H:%M")
astronomy_today_sunset = pytz.utc.localize(datetime.datetime.strptime(astronomy_today_sunset_json_utc, '%Y-%m-%dT%H:%M:%S.%fZ')).astimezone(pytz.timezone('Europe/Berlin')).strftime("%H:%M")

astronomy_today_moonillu = parsed_apidata_astro['astroData'][0]['moon']['riseSet']['percentIlluminated']
astronomy_today_moonage = parsed_apidata_astro['astroData'][0]['moon']['riseSet']['moonage']
astronomy_today_moonphase = astronomy_today_moonage / 29.5 * 100

astronomy_today_moonphase_icon = moonicon_mapping(astronomy_today_moonphase)

logging.info("- astronomy_today | sunrise: %s, sunset %s" % (astronomy_today_sunrise, astronomy_today_sunset))
logging.info("- astronomy_today | moonphase_icon: %s, moonphase: %.0f%%, moonage: %.1f days, moonilluminated %s%%" % (astronomy_today_moonphase_icon, astronomy_today_moonphase, astronomy_today_moonage, astronomy_today_moonillu))


## Hourly
## https://api.weather.com/v1/geocode/52.52/13.40/forecast/hourly/48hour.json?apiKey=KEY&units=m&language=de-DE
parsed_apidata_hourly = wu_fetch(
        "%s/v1/geocode/%s/%s/forecast/hourly/48hour.json?apiKey={key}&units=m&language=de-DE" %
        (WEATHER_URL_NEW, LATITUDE, LONGTITUDE), "hourly")

weatherdata_hourly_time = []
weatherdata_hourly_iconcode = []
weatherdata_hourly_icon = []
weatherdata_hourly_temp = []
weatherdata_hourly_wind = []
weatherdata_hourly_rain = []
weatherdata_hourly_rainint = []
weatherdata_hourly_rainint_snow = []

## array 0 not ever forcast for the next hour
RBEG = 0
REND = 24
for bi in parsed_apidata_hourly['forecasts']:
        if bi['fcst_valid'] == TIME_NEXTHOUR:
                RBEG = parsed_apidata_hourly['forecasts'].index(bi)
                REND = RBEG + 24

ai = 0
for i in range(RBEG, REND):
        weatherdata_hourly_time.append(datetime.datetime.fromtimestamp(int(parsed_apidata_hourly['forecasts'][i]['fcst_valid'])).strftime("%H"))
        weatherdata_hourly_iconcode.append(parsed_apidata_hourly['forecasts'][i]['icon_code'])
        weatherdata_hourly_icon.append(icon_mapping(weatherdata_hourly_iconcode[ai]))
        weatherdata_hourly_temp.append(parsed_apidata_hourly['forecasts'][i]['temp'])
        weatherdata_hourly_wind.append(parsed_apidata_hourly['forecasts'][i]['wspd'])
        weatherdata_hourly_rain.append(min(99, parsed_apidata_hourly['forecasts'][i]['pop'] or 0))  # max. 99 %, 100 kollidiert im Layout
        weatherdata_hourly_rainint.append(parsed_apidata_hourly['forecasts'][i]['qpf'])
        weatherdata_hourly_rainint_snow.append(parsed_apidata_hourly['forecasts'][i]['snow_qpf'])

        logging.info("- weatherdata_hourly | hour: %s, iconcode: %s, icon: %s, temp: %s, wind: %s km/h, pop: %s%%, rain: %s mm" % (weatherdata_hourly_time[ai], weatherdata_hourly_iconcode[ai], weatherdata_hourly_icon[ai], weatherdata_hourly_temp[ai], weatherdata_hourly_wind[ai], weatherdata_hourly_rain[ai], weatherdata_hourly_rainint[ai]+weatherdata_hourly_rainint_snow[ai]))

        ai = ai + 1


## Daily
## https://api.weather.com/v1/geocode/52.52/13.40/forecast/daily/5day.json?apiKey=KEY&language=de-DE&units=m
parsed_apidata_daily = wu_fetch(
        "%s/v1/geocode/%s/%s/forecast/daily/5day.json?apiKey={key}&units=m&language=de-DE" %
        (WEATHER_URL_NEW, LATITUDE, LONGTITUDE), "daily")

weatherdata_forecast_date = []
weatherdata_forecast_weekday = []
weatherdata_forecast_iconD = []
weatherdata_forecast_iconN = []
weatherdata_forecast_iconcodeD = []
weatherdata_forecast_iconcodeN = []
weatherdata_forecast_tempD = []
weatherdata_forecast_tempN = []
weatherdata_forecast_windD = []
weatherdata_forecast_windN = []
weatherdata_forecast_rainD = []
weatherdata_forecast_rainN = []
weatherdata_forecast_rainintD = []
weatherdata_forecast_rainintN = []
weatherdata_forecast_rainint_snowD = []
weatherdata_forecast_rainint_snowN = []
##
weatherdata_forecast_icon = []
weatherdata_forecast_templow = []
weatherdata_forecast_temphigh = []
weatherdata_forecast_wind = []
weatherdata_forecast_rain = []
weatherdata_forecast_rainint = []

## ab 15:00 bis 3:10, am nächsten morgen, kein "day" mehr im JSON-Output
RBEG = 0
REND = 3
if 'day' not in parsed_apidata_daily['forecasts'][0]:
        RBEG = 1
        REND = 4

ai = 0
for i in range(RBEG, REND):
        weatherdata_forecast_date.append(datetime.datetime.fromtimestamp(int(parsed_apidata_daily['forecasts'][i]['fcst_valid'])).strftime("%d.%m."))
        weatherdata_forecast_weekday.append(datetime.datetime.fromtimestamp(int(parsed_apidata_daily['forecasts'][i]['fcst_valid'])).strftime("%a"))
        weatherdata_forecast_iconcodeD.append(parsed_apidata_daily['forecasts'][i]['day']['icon_code'])
        weatherdata_forecast_iconcodeN.append(parsed_apidata_daily['forecasts'][i]['night']['icon_code'])
        weatherdata_forecast_iconD.append(icon_mapping(weatherdata_forecast_iconcodeD[ai]))
        weatherdata_forecast_iconN.append(icon_mapping(weatherdata_forecast_iconcodeN[ai]))
        weatherdata_forecast_tempD.append(parsed_apidata_daily['forecasts'][i]['day']['temp'])
        weatherdata_forecast_tempN.append(parsed_apidata_daily['forecasts'][i]['night']['temp'])
        weatherdata_forecast_windD.append(parsed_apidata_daily['forecasts'][i]['day']['wspd'])
        weatherdata_forecast_windN.append(parsed_apidata_daily['forecasts'][i]['night']['wspd'])
        weatherdata_forecast_rainD.append(parsed_apidata_daily['forecasts'][i]['day']['pop'])
        weatherdata_forecast_rainN.append(parsed_apidata_daily['forecasts'][i]['night']['pop'])
        weatherdata_forecast_rainintD.append(parsed_apidata_daily['forecasts'][i]['day']['qpf'])
        weatherdata_forecast_rainintN.append(parsed_apidata_daily['forecasts'][i]['night']['qpf'])
        weatherdata_forecast_rainint_snowD.append(parsed_apidata_daily['forecasts'][i]['day']['snow_qpf'])
        weatherdata_forecast_rainint_snowN.append(parsed_apidata_daily['forecasts'][i]['night']['snow_qpf'])
        logging.info("- forecast_daily | day: %s, %s, icon: %s, temp: %s, wind: %s km/h, pop: %s%%, rain: %s mm" % (weatherdata_forecast_weekday[ai], weatherdata_forecast_date[ai], weatherdata_forecast_iconD[ai], weatherdata_forecast_tempD[ai], weatherdata_forecast_windD[ai], weatherdata_forecast_rainD[ai], weatherdata_forecast_rainintD[ai]+weatherdata_forecast_rainint_snowD[ai]))
        logging.info("- forecast_daily | night: %s, %s, icon: %s, temp: %s, wind: %s km/h, pop: %s%%, rain: %s mm" % (weatherdata_forecast_weekday[ai], weatherdata_forecast_date[ai], weatherdata_forecast_iconN[ai], weatherdata_forecast_tempN[ai], weatherdata_forecast_windN[ai], weatherdata_forecast_rainN[ai], weatherdata_forecast_rainintN[ai]+weatherdata_forecast_rainint_snowN[ai]))
        # summary
        weatherdata_forecast_icon.append(weatherdata_forecast_iconD[ai])
        weatherdata_forecast_templow.append(weatherdata_forecast_tempN[ai])
        weatherdata_forecast_temphigh.append(weatherdata_forecast_tempD[ai])
        weatherdata_forecast_wind.append( max(weatherdata_forecast_windD[ai], weatherdata_forecast_windN[ai]) )
        weatherdata_forecast_rain.append( min(99, max(weatherdata_forecast_rainD[ai] or 0, weatherdata_forecast_rainN[ai] or 0)) )  # max. 99 %, 100 kollidiert im Layout
        weatherdata_forecast_rainint.append( weatherdata_forecast_rainintD[ai]+weatherdata_forecast_rainint_snowD[ai]+weatherdata_forecast_rainintN[ai]+weatherdata_forecast_rainint_snowN[ai] )
        logging.info("- forecast_daily | summary: %s, %s, icon: %s, temp+: %s, temp-: %s, wind: %s km/h, pop: %s%%, rain: %s mm" % (weatherdata_forecast_weekday[ai], weatherdata_forecast_date[ai], weatherdata_forecast_icon[ai], weatherdata_forecast_temphigh[ai], weatherdata_forecast_templow[ai], weatherdata_forecast_wind[ai], weatherdata_forecast_rain[ai], weatherdata_forecast_rainint[ai]))
        ai = ai + 1

today = datetime.datetime.now().strftime("%a")
day_in_first_array = weatherdata_forecast_weekday[0]

if today == day_in_first_array:
        DAYTXT = "Heute"
else:
        DAYTXT = "Morgen"



############################################################
# SVG einlesen, Output zusammensuchen und SVG/PNG generieren
### http://www.svgminify.com > then copy/paste "defs"

for ROOM in ROOMS:

        output_base = "/var/www/html/esp32-display-800x480-weather/weatherdata-%s" % (ROOM.lower())
        ROOM1 = "%s" % (ROOM)

        output = codecs.open(SVG_FILE, "r", encoding="utf-8").read()

        output = output.replace("$TEXT", str(weatherdata_now_text))
        output = output.replace("$C_ICON", str(weatherdata_now_icon))
        output = asInteger(output, "$C_TEMP", weatherdata_now_temp, "°")
        output = output.replace("$C_TEM_MAX", str('%.1f' % (float(weatherdata_now_temp_max))))
        output = output.replace("$C_TEM_MIN", str('%.1f' % (float(weatherdata_now_temp_min))))
        output = asInteger(output, "$C_HUMI", weatherdata_now_humi, "")
        output = output.replace("$C_HUM_MAX", str('%.0f' % (float(weatherdata_now_humi_max))))
        output = output.replace("$C_HUM_MIN", str('%.0f' % (float(weatherdata_now_humi_min))))
        output = asInteger(output, "$C_WIND", weatherdata_now_windspeed, "")
        output = output.replace("$C_WIN_DIR", str(weatherdata_now_winddirection))
        output = asInteger(output, "$C_WIN_MAX", weatherdata_now_windgust, "")
        output = asIntegerTenOrMinusTen(output, "$C_RAIN", float(weatherdata_now_rain), "")
        output = output.replace("$C_SUNRISE", str(astronomy_today_sunrise))
        output = output.replace("$C_SUNSET", str(astronomy_today_sunset))
        output = output.replace("$C_MOON", str("%.0f" % (float(astronomy_today_moonillu))))
        output = output.replace("$C_MOO_ICO", str(astronomy_today_moonphase_icon))

        zeitstempel = datetime.datetime.now().strftime("%d. %B %Y um %H:%M")
        output = output.replace("$TIME", f"Wetterdaten aktualisiert am {zeitstempel}")
        output = output.replace("$LOC", str(CITY))

        output = output.replace("$DAYTXT", str(DAYTXT))
        for i in range(0, 3):
                output = replace_daily(output, str(i+1), weatherdata_forecast_weekday[i], weatherdata_forecast_icon[i], weatherdata_forecast_templow[i], weatherdata_forecast_temphigh[i], weatherdata_forecast_wind[i], weatherdata_forecast_rain[i], weatherdata_forecast_rainint[i])

        for i in range(0, 24):
                output = replace_hourly(output, str(i+1).zfill(2), weatherdata_hourly_time[i], weatherdata_hourly_icon[i], weatherdata_hourly_rain[i], weatherdata_hourly_rainint[i]+weatherdata_hourly_rainint_snow[i], weatherdata_hourly_temp[i], weatherdata_hourly_wind[i])

        if ROOM == "Bad":
                ROOM2 = "Wohnzimmer"
                output = output.replace("$ROOM1", str(ROOM1))
                output = output.replace("$ROOM2", str(ROOM2))
                output = output.replace("$I_TEMP", str('%.1f' % (float(weatherdata_now_bathr_temp))))
                output = output.replace("$I_TEM_MIN", str('%.1f' % (float(weatherdata_now_bathr_temp_min))))
                output = output.replace("$I_TEM_MAX", str('%.1f' % (float(weatherdata_now_bathr_temp_max))))
                output = output.replace("$I_HUMI", str('%.0f' % (float(weatherdata_now_bathr_humi))))
                output = output.replace("$I_HUM_MIN", str('%.0f' % (float(weatherdata_now_bathr_humi_min))))
                output = output.replace("$I_HUM_MAX", str('%.0f' % (float(weatherdata_now_bathr_humi_max))))
                output = output.replace("$I_AIRQ", str(weatherdata_now_livingr_co2))
                output = output.replace("$I_AIR_MIN", str('%.0f' % (float(weatherdata_now_livingr_co2_min))))
                output = output.replace("$I_AIR_MAX", str('%.0f' % (float(weatherdata_now_livingr_co2_max))))
                output = output.replace("$I_NOIS", str(weatherdata_now_livingr_noise))
                output = output.replace("$I_NOI_MIN", str('%.0f' % (float(weatherdata_now_livingr_noise_min))))
                output = output.replace("$I_NOI_MAX", str('%.0f' % (float(weatherdata_now_livingr_noise_max))))

        if ROOM == "Wohnzimmer":
                ROOM2 = ""
                output = output.replace("$ROOM1", str(ROOM1))
                output = output.replace("$ROOM2", str(ROOM2))
                output = output.replace("$I_TEMP", str('%.1f' % (float(weatherdata_now_livingr_temp))))
                output = output.replace("$I_TEM_MIN", str('%.1f' % (float(weatherdata_now_livingr_temp_min))))
                output = output.replace("$I_TEM_MAX", str('%.1f' % (float(weatherdata_now_livingr_temp_max))))
                output = output.replace("$I_HUMI", str('%.0f' % (float(weatherdata_now_livingr_humi))))
                output = output.replace("$I_HUM_MIN", str('%.0f' % (float(weatherdata_now_livingr_humi_min))))
                output = output.replace("$I_HUM_MAX", str('%.0f' % (float(weatherdata_now_livingr_humi_max))))
                output = output.replace("$I_AIRQ", str(weatherdata_now_livingr_co2))
                output = output.replace("$I_AIR_MIN", str('%.0f' % (float(weatherdata_now_livingr_co2_min))))
                output = output.replace("$I_AIR_MAX", str('%.0f' % (float(weatherdata_now_livingr_co2_max))))
                output = output.replace("$I_NOIS", str(weatherdata_now_livingr_noise))
                output = output.replace("$I_NOI_MIN", str('%.0f' % (float(weatherdata_now_livingr_noise_min))))
                output = output.replace("$I_NOI_MAX", str('%.0f' % (float(weatherdata_now_livingr_noise_max))))

        # SVG speichern
        with open(SVG_OUTPUT, "w") as file:
            file.write(output)
        print("SVG (%s): Erfolgreich mit Wetterdaten befüllt." % ROOM)

        # PNG (SVG in PNG konvertieren)
        png_output = f"{output_base}.png"
        cairosvg.svg2png(url=SVG_OUTPUT, write_to=png_output)
        print("- PNG: SVG-Code erfolgreich in PNG umgewandelt.")

        # JPEG (PNG öffnen, weißem Hintergrund hinzufügen und als JPEG speichern)
        png_image = Image.open(png_output)
        background = Image.new("RGB", png_image.size, (255, 255, 255))
        background.paste(png_image, (0, 0), png_image)
        jpeg_output = f"{output_base}.jpg"
        background.save(jpeg_output, "JPEG")
        print("- JPEG: PNG erfolgreich in JPEG umgewandelt und mit einem weißen Hintergrund versehen.")

        # BIN (PNG öffnen, in 4 Graustufen umwandeln und BIN speichern)
        img_4g = convert_image_to_4g(png_output)
        bin_output = f"{output_base}.bin"
        save_as_bin(img_4g, bin_output)
        print("- BIN: PNG in 4-Graustufen-Bild umwandeln und als Binärdatei für ESP32 speichern.")

logging.info("SCRIPT END\n")
