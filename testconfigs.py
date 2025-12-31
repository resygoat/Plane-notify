import configparser
import os

config_path = './configs/config.ini'

if not os.path.exists(config_path):
    print(f"❌ Config file not found at: {config_path}")
    exit(1)

config = configparser.ConfigParser()
config.read(config_path)

print("✅ Config loaded.")
print("Sections found:", config.sections())

if 'OPENSKY' not in config:
    print("❌ OPENSKY section not found.")
else:
    print("✅ OPENSKY section found.")
    print("USERNAME:", config.get('OPENSKY', 'USERNAME', fallback='(missing)'))
    print("PASSWORD:", config.get('OPENSKY', 'PASSWORD', fallback='(missing)'))
