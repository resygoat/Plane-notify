import time
import requests
import configparser
from defDiscord import sendDis

# Load main config
main_config = configparser.ConfigParser()
main_config.read('./configs/mainconf.ini')

role_id = main_config.get('DISCORD', 'ROLE_ID', fallback=None)
if role_id and role_id.lower() == "none" or role_id.strip() == "":
    role_id = None

URL = "https://opensky-network.org/api/states/all?icao24=a988ec"
check_interval = 300  # 20 minutes
service_was_down = True  # Assume it's down at start

while True:
    try:
        response = requests.get(URL)
        if response.status_code == 200:
            if service_was_down:
                # Only send Discord notification when service comes back online
                msg = "✅ OpenSky API is back online!"
                print(msg)
                if main_config.getboolean('DISCORD', 'ENABLE'):
                    sendDis(msg, main_config, role_id=role_id)
                service_was_down = False
            else:
                print("OpenSky still online, no notification needed.")
        else:
            print(f"OpenSky down (status {response.status_code}), retrying in {check_interval} seconds...")
            service_was_down = True
    except Exception as e:
        print(f"Error connecting to OpenSky: {e}. Retrying in {check_interval} seconds...")
        service_was_down = True

    time.sleep(check_interval)
