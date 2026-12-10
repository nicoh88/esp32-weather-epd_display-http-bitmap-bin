#!/root/Scripts/py_venv_scripts/bin/python3
##!/usr/bin/python3

#######################################################
### Author: nicoh88 (https://github.com/nicoh88)     #
#######################################################

# get crypto data from coinmarketcap api


##############
# Bibliotheken
import logging
import time
import os
import datetime
import locale
import codecs
import requests
import json
import pytz
import cairosvg

from PIL import Image, ImageOps, ImageEnhance
import numpy as np
import xml.etree.ElementTree as ET



######################
# Deutsches Zeitformat
locale.setlocale(locale.LC_TIME, "de_DE.UTF-8")


###########
# Variablen
API_URL = "https://pro-api.coinmarketcap.com/v2/cryptocurrency/quotes/latest"
API_KEY = "YOUR_COINMARKETCAP_API_KEY"
CRYPTO_SLUGS = "bitcoin,ethereum,solana"
CONVERT = "USD"

PATH = "/root/Scripts"
LOG = "log/cron_esp32-display-800x480-crypto.log"
OUTPUT_DIR = "/var/www/html/esp32-display-800x480-crypto"
SVG_FILE = "%s/cron_esp32-display-800x480-crypto_preprocess.svg" % PATH
SVG_OUTPUT = "%s/cron_esp32-display-800x480-crypto_output.svg" % PATH
TMP_OUTPUT = "%s/cron_esp32-display-800x480-crypto_tmp.png" % PATH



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

# Funktion zur Formatierung der prozentualen Veränderungen
def format_percent_change(value):
    if abs(value) >= 10:
        return f"{value:.0f}%"
    else:
        return f"{value:.2f}%"

# Funktion zur Formatierung des Preises
def format_price(value):
    return f"{value:,.0f}".replace(",", "_").replace(".", ",").replace("_", ".")

# Funktion zur Bestimmung des Richtungspfeils
def get_arrow_icon(percent_change_24h):
    if percent_change_24h >= 10:
        return "arrow_up"
    elif percent_change_24h >= 2:
        return "arrow_up-right"
    elif -2 < percent_change_24h < 2:
        return "arrow_right"
    elif percent_change_24h <= -10:
        return "arrow_down"
    else:
        return "arrow_down-right"

# Funktion zur Konvertierung in Binärdatei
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



#####################
# API-Abfrage CoinMarketCap
## curl -H "X-CMC_PRO_API_KEY: YOUR_COINMARKETCAP_API_KEY" -H "Accept: application/json" -d "slug=bitcoin,ethereum,solana&convert=USD" -G https://pro-api.coinmarketcap.com/v2/cryptocurrency/quotes/latest
tries = 0
max_tries = 5
while tries < max_tries:
    try:
        headers = {
            "X-CMC_PRO_API_KEY": API_KEY,
            "Accept": "application/json"
        }
        params = {
            "slug": CRYPTO_SLUGS,
            "convert": CONVERT
        }
        response = requests.get(API_URL, headers=headers, params=params, timeout=20)
        response.raise_for_status()
        crypto_data = response.json()
        logging.info("OK | CoinMarketCap API request successfully")

        break  # Erfolgreich, Schleife verlassen
    except requests.exceptions.HTTPError as e:
        tries += 1
        logging.warning(f"WARN | CoinMarketCap API request not successful - error {e.response.status_code} on trial {tries}")
        time.sleep(10)
    except requests.exceptions.RequestException as e:
        tries += 1
        logging.warning(f"WARN | CoinMarketCap API request failed - error {e} on trial {tries}")
        time.sleep(10)
else:
    logging.error("FAIL | CoinMarketCap API request failed after maximum retries")
    print("Fehler: API-Anfrage fehlgeschlagen nach maximalen Versuchen.")
    exit(1)



# SVG-Template aktualisieren
with open(SVG_FILE, "r", encoding="utf-8") as file:
    svg_content = file.read()

for crypto in crypto_data['data'].values():
    name = crypto['name'].lower()
    quote = crypto['quote'][CONVERT]
    price = quote['price']
    percent_change_1h = quote['percent_change_1h']
    percent_change_24h = quote['percent_change_24h']
    percent_change_7d = round(quote['percent_change_7d'])
    percent_change_30d = round(quote['percent_change_30d'])
    percent_change_90d = round(quote['percent_change_90d'])
    
    svg_content = svg_content.replace(f"${name}_price", format_price(price))
    svg_content = svg_content.replace(f"${name}_percent_change_1h", format_percent_change(percent_change_1h))
    svg_content = svg_content.replace(f"${name}_percent_change_24h", format_percent_change(percent_change_24h))
    svg_content = svg_content.replace(f"${name}_percent_change_7d", f"{percent_change_7d}%")
    svg_content = svg_content.replace(f"${name}_percent_change_30d", f"{percent_change_30d}%")
    svg_content = svg_content.replace(f"${name}_percent_change_90d", f"{percent_change_90d}%")
    svg_content = svg_content.replace(f"${name}_arrow", get_arrow_icon(percent_change_24h))

zeitstempel = datetime.datetime.now().strftime("%d. %B %Y um %H:%M")
svg_content = svg_content.replace("$TIME", f"Kurse der Kryptowährungen aktualisiert am {zeitstempel}")



# SVG-Template speichern
with open(SVG_OUTPUT, "w", encoding="utf-8") as file:
    file.write(svg_content)

# Konvertierung in PNG und JPG
if not os.path.exists(OUTPUT_DIR):
    os.makedirs(OUTPUT_DIR)

png_output = os.path.join(OUTPUT_DIR, "crypto_data.png")
jpg_output = os.path.join(OUTPUT_DIR, "crypto_data.jpg")
bin_output = os.path.join(OUTPUT_DIR, "crypto_data.bin")

cairosvg.svg2png(url=SVG_OUTPUT, write_to=png_output)

png_image = Image.open(png_output)
background = Image.new("RGB", png_image.size, (255, 255, 255))
background.paste(png_image, (0, 0), png_image)
background.save(jpg_output, "JPEG")

img_4g = convert_image_to_4g(png_output)
save_as_bin(img_4g, bin_output)

