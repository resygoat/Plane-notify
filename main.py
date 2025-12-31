import configparser
import time
import os
import platform
import signal
import sys
from datetime import datetime
import pytz
import requests
from planeClass import Plane
from colorama import Fore, Back, Style
import csv
from math import radians, cos, sin, sqrt, atan2

# Initialize colorama
if platform.system() == "Windows":
    from colorama import init
    init(convert=True)
elif platform.system() == "Linux":
    if os.path.exists("/tmp/plane-notify"):
        import shutil
        shutil.rmtree("/tmp/plane-notify")
    os.makedirs("/tmp/plane-notify/chrome")

# Set working directory
abspath = os.path.abspath(__file__)
dname = os.path.dirname(abspath)
os.chdir(dname)
sys.path.extend([os.getcwd()])

# Dependencies folder
if not os.path.isdir("./dependencies/"):
    os.mkdir("./dependencies/")

# Config
main_config = configparser.ConfigParser()
main_config.read('./configs/mainconf.ini')

# Discord role
role_id = None
if main_config.getboolean('DISCORD', 'ENABLE'):
    from defDiscord import sendDis
    role_id = main_config.get('DISCORD', 'ROLE_ID', fallback=None)
    if role_id and role_id.lower() == "none" or role_id.strip() == "":
        role_id = None
    sendDis("Started", main_config, role_id=role_id)

# Graceful exit
def service_exit(signum, frame):
    if main_config.getboolean('DISCORD', 'ENABLE'):
        sendDis("Service Stop", main_config, role_id=role_id)
    raise SystemExit("Service Stop")

signal.signal(signal.SIGTERM, service_exit)

# Load airports
AIRPORTS_FILE = "/Users/harryzelnick/plane-notify/dependencies/airports.csv"
REGIONS_FILE = "/Users/harryzelnick/plane-notify/dependencies/regions.csv"

airports = {}
with open(AIRPORTS_FILE, encoding='utf-8') as f:
    reader = csv.DictReader(f)
    for row in reader:
        try:
            lat = float(row['latitude_deg'])
            lon = float(row['longitude_deg'])
            airports[row['ident']] = {
                'name': row['name'],
                'lat': lat,
                'lon': lon,
                'municipality': row.get('municipality', ''),
                'iso_region': row.get('iso_region', '')
            }
        except:
            continue

regions = {}
with open(REGIONS_FILE, encoding='utf-8') as f:
    reader = csv.DictReader(f)
    for row in reader:
        regions[row['code']] = row.get('name', '')

# Haversine distance helper
def distance(lat1, lon1, lat2, lon2):
    R = 6371.0
    lat1_r, lon1_r = radians(lat1), radians(lon1)
    lat2_r, lon2_r = radians(lat2), radians(lon2)
    dlat = lat2_r - lat1_r
    dlon = lon2_r - lon1_r
    a = sin(dlat/2)**2 + cos(lat1_r) * cos(lat2_r) * sin(dlon/2)**2
    c = 2 * atan2(sqrt(a), sqrt(1-a))
    return R * c

# Find nearest airport
def get_nearest_airport(lat, lon):
    nearest = None
    min_dist = float('inf')
    for icao, data in airports.items():
        d = distance(lat, lon, data['lat'], data['lon'])
        if d < min_dist:
            min_dist = d
            nearest = icao
    if nearest:
        airport = airports[nearest]
        region_code = airport.get('iso_region', '')
        region_name = regions.get(region_code, 'NA')
        city = airport.get('municipality', 'NA')
        country = region_code.split('-')[-1] if region_code else 'NA'
        return f"{airport['name']} ({nearest}), {city}, {region_name}, {country}"
    return "Unknown"

# Special planes (Travis)
SPECIAL_PLANES = {
    "a988ec": {
        "nickname": "Travis",
        "tail": "N713TS"
    }
}

# Load plane configs
planes = {}
print("Found the following configs")
for dirpath, dirname, filenames in os.walk("./configs"):
    for filename in [f for f in filenames if f.endswith(".ini") and f != "mainconf.ini"]:
        if "disabled" not in dirpath:
            print(os.path.join(dirpath, filename))
            plane_config = configparser.ConfigParser()
            plane_config.read(os.path.join(dirpath, filename))
            planes[plane_config.get('DATA', 'ICAO').upper()] = Plane(
                plane_config.get('DATA', 'ICAO'),
                os.path.join(dirpath, filename),
                plane_config
            )

print(f"{len(planes)} planes configured")

# Timezone
try:
    tz = pytz.timezone(main_config.get('DATA', 'TZ'))
except pytz.exceptions.UnknownTimeZoneError:
    tz = pytz.UTC

# OpenSky token
def get_opensky_token(client_id, client_secret):
    url = "https://auth.opensky-network.org/auth/realms/opensky-network/protocol/openid-connect/token"
    data = {"grant_type": "client_credentials", "client_id": client_id, "client_secret": client_secret}
    response = requests.post(url, data=data)
    return response.json().get("access_token")

CLIENT_ID = "hzels-api-client"
CLIENT_SECRET = "fOjxpKZyf1s0oC6qBOTjcG360IZeMuVv"

# Initialize previous state
for p in planes.values():
    p.was_in_air = None
    p.altitude_alerts_sent = set()  # Track 10k alerts

# Main loop
running_count = 0
while True:
    start_time = time.time()
    running_count += 1
    datetime_tz = datetime.now(tz)
    header = ("-------- " + str(running_count) + " -------- " +
              str(datetime_tz.strftime("%I:%M:%S %p")) +
              " ---------------------------------------------------------------------------")
    print(f"{Back.GREEN} {Fore.BLACK} {header[0:100]} {Style.RESET_ALL}")

    # Refresh OpenSky token
    TOKEN = get_opensky_token(CLIENT_ID, CLIENT_SECRET)
    headers = {"Authorization": f"Bearer {TOKEN}"}

    now_unix = int(datetime.now(tz).timestamp())
    lookback_sec = 20 * 60

    for icao, plane in planes.items():
        nickname = plane.config.get('DISCORD', 'NICKNAME', fallback='Unknown')
        in_air = False
        latitude, longitude = None, None
        altitude = 0
        last_flight = None

        # Live single-hex query
        state = None
        try:
            resp = requests.get(f"https://opensky-network.org/api/states/all?icao24={icao.lower()}", headers=headers).json()
            if resp.get("states"):
                state = resp["states"][0]
            else:
                # check by tail for Travis
                if icao in SPECIAL_PLANES:
                    tail = SPECIAL_PLANES[icao]["tail"]
                    for s in requests.get("https://opensky-network.org/api/states/all", headers=headers).json().get("states", []):
                        if s[1] and tail in s[1]:
                            state = s
                            break
        except Exception as e:
            print(f"Error fetching live state for {icao}: {e}")

        if state:
            on_ground = state[8]
            altitude = state[13] or 0
            velocity = state[9] or 0
            latitude = state[6] or None
            longitude = state[5] or None
            in_air = not on_ground and (altitude > 300 or velocity > 30)

        # Fallback to historical only if plane was previously in air
        if not state and plane.was_in_air:
            try:
                dep_resp = requests.get(
                    f"https://opensky-network.org/api/flights/departure?icao24={icao.lower()}&begin={now_unix-lookback_sec}&end={now_unix}",
                    headers=headers
                ).json()
                arr_resp = requests.get(
                    f"https://opensky-network.org/api/flights/arrival?icao24={icao.lower()}&begin={now_unix-lookback_sec}&end={now_unix}",
                    headers=headers
                ).json()
                last_flight = None
                if dep_resp:
                    last_flight = dep_resp[-1]
                if arr_resp:
                    last_arrival = arr_resp[-1]
                    if (not last_flight) or (last_arrival['lastSeen'] > last_flight['firstSeen']):
                        last_flight = last_arrival
                        in_air = False
            except Exception as e:
                print(f"Error fetching historical for {icao}: {e}")

        # Determine airport
        airport_name = "Unknown"
        if last_flight:
            airport_icao = last_flight.get('estArrivalAirport') or last_flight.get('estDepartureAirport')
            if airport_icao:
                airport_name = get_nearest_airport(airports.get(airport_icao, {}).get('lat', 0),
                                                   airports.get(airport_icao, {}).get('lon', 0))
        elif latitude and longitude:
            airport_name = get_nearest_airport(latitude, longitude)

        # ADSB link
        adsb_link = f"https://globe.adsbexchange.com/?icao={icao}"

        # Altitude alert (single 10k threshold)
        if in_air and altitude <= 10000 and 10000 not in plane.altitude_alerts_sent:
            msg = f"{nickname} ({icao}) descending through 10,000 ft {adsb_link}"
            print(msg)
            if main_config.getboolean('DISCORD', 'ENABLE'):
                sendDis(msg, main_config, role_id)
            plane.altitude_alerts_sent.add(10000)

        if not in_air:
            plane.altitude_alerts_sent.clear()

        # Landing / takeoff detection (landing if below 1k)
        if plane.was_in_air is not None:
            if plane.was_in_air and (not in_air or altitude <= 1000):
                msg = f"{nickname} ({icao}) landed at {airport_name} {adsb_link}"
                print(msg)
                if main_config.getboolean('DISCORD', 'ENABLE'):
                    sendDis(msg, main_config, role_id)
                in_air = False
            elif not plane.was_in_air and in_air:
                msg = f"{nickname} ({icao}) took off from {airport_name} {adsb_link}"
                print(msg)
                if main_config.getboolean('DISCORD', 'ENABLE'):
                    sendDis(msg, main_config, role_id)

        plane.was_in_air = in_air
        status = "IN AIR" if in_air else "ON GROUND"
        print(f"{icao} ({nickname}): {status} alt {altitude}")

    elapsed = time.time() - start_time
    print(f"Loop completed in {round(elapsed,2)} seconds\n")

    # Sleep loop
    sleep_sec = 1200
    for i in range(sleep_sec, 0, -1):
        sys.stdout.write("\r")
        sys.stdout.write(Back.RED + f"Sleep {i} seconds..." + Style.RESET_ALL)
        sys.stdout.flush()
        time.sleep(1)
    sys.stdout.write(Back.RED + ('\x1b[1K\rSlept for ' + str(sleep_sec) + ' seconds') + Style.RESET_ALL)
    print()
