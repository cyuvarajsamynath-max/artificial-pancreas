"""Hardware simulator: sends glucose, heart rate, temperature, activity to the API.

Live demo keys (type + Enter while it runs):
  m = meal (glucose rises)
  i = insulin dose (glucose falls)
  e = exercise (HR up, glucose falls)
  l = sudden low glucose drop (hypoglycemia demo)
"""
import json
import random
import threading
import time
import urllib.request
from datetime import datetime

DB_URL = "https://artificial-pancreas-5b624-default-rtdb.asia-southeast1.firebasedatabase.app"
INTERVAL = 3  # seconds between readings

s = {"glucose": 120.0, "carbs": 0.0, "iob": 0.0, "exercise": 0}


def keys():
    while True:
        k = input().strip().lower()
        if k == "m":
            s["carbs"] += 60
        elif k == "i":
            s["iob"] += 4
        elif k == "e":
            s["exercise"] = 15
        elif k == "l":
            s["glucose"] -= 35


def step():
    absorb = s["carbs"] * 0.15
    s["carbs"] -= absorb
    acted = s["iob"] * 0.12
    s["iob"] -= acted
    ex = s["exercise"] > 0
    if ex:
        s["exercise"] -= 1
    s["glucose"] += (absorb * 1.2 - acted * 15 - (2.5 if ex else 0)
                     + (110 - s["glucose"]) * 0.01 + random.uniform(-0.8, 0.8))
    s["glucose"] = max(40, min(400, s["glucose"]))
    return {
        "glucose": round(s["glucose"], 1),
        "heart_rate": round(72 + (35 if ex else 0) + random.uniform(-3, 3), 1),
        "temperature": round(36.6 + (0.4 if ex else 0) + random.uniform(-0.1, 0.1), 2),
        "activity": round(random.uniform(6, 10) if ex else random.uniform(0, 2), 1),
    }


def firebase(method, path, d):
    req = urllib.request.Request(f"{DB_URL}/{path}.json", json.dumps(d).encode(),
                                 {"Content-Type": "application/json"}, method=method)
    urllib.request.urlopen(req, timeout=5).read()


def send(d):
    d["time"] = datetime.now().isoformat(timespec="seconds")
    firebase("POST", "readings", d)   # full history (new entry each time)
    firebase("PUT", "latest", d)      # latest value for live dashboard


if __name__ == "__main__":
    threading.Thread(target=keys, daemon=True).start()
    print(__doc__)
    while True:
        d = step()
        try:
            send(d)
            print(d)
        except Exception as e:
            print("API not reachable:", e)
        time.sleep(INTERVAL)
