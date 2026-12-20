"""Run on a Raspberry Pi 4 with a bare DHT22 on BCM GPIO18."""
import os
import time

import adafruit_dht
import board
import requests

URL = "https://api.thingspeak.com/update"
SITES = {"A": (14.5995, 120.9842), "B": (14.6760, 121.0437),
         "C": (14.5547, 121.0244)}
STATION = os.getenv("STATION", "A").strip().upper()
WRITE_API_KEY = os.getenv("WRITE_API_KEY", "").strip()


def send_reading(sensor):
    t, h = sensor.temperature, sensor.humidity
    if t is None or h is None or not (-40 <= t <= 80 and 0 <= h <= 100):
        raise ValueError("Missing or out-of-range DHT22 reading")
    print(f"{STATION} | {t:.1f} °C | {h:.1f}% RH", flush=True)
    lat, lon = SITES[STATION]
    data = {"api_key": WRITE_API_KEY, "field1": t, "field2": h,
            "lat": lat, "long": lon}
    r = requests.post(URL, data=data, timeout=8, allow_redirects=False)
    body = r.text.strip()
    if r.status_code == 200 and body.isdecimal() and int(body) > 0:
        print(f"Uploaded | entry {body}", flush=True)
    else:
        print(f"Upload unconfirmed | HTTP {r.status_code} | check feed")


def main():
    if STATION not in SITES or not WRITE_API_KEY:
        raise SystemExit("Set STATION to A, B or C and set WRITE_API_KEY")
    sensor = adafruit_dht.DHT22(board.D18, use_pulseio=False)
    try:
        time.sleep(2)  # Let the sensor settle.
        while True:
            start = time.monotonic()
            try:
                send_reading(sensor)
            except requests.RequestException as err:
                print("Network error |", type(err).__name__)
            except (RuntimeError, ValueError, OSError) as err:
                print("Reading skipped |", err)
            elapsed = time.monotonic() - start
            time.sleep(20 - elapsed if elapsed < 20 else 20)
    except KeyboardInterrupt:
        print("Stopped")
    finally:
        sensor.exit()


if __name__ == "__main__":
    main()
