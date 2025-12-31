import configparser
import os
import glob

print("🔍 Searching for all .ini files in ./configs/ ...")
ini_files = glob.glob("./configs/*.ini")
print(f"🗂 Found INI files: {ini_files}\n")

# Create configparser
main_config = configparser.ConfigParser()

# Attempt to load the main config
config_path = "./configs/config.ini"
read_files = main_config.read(config_path)

print(f"📄 Attempted to load: {config_path}")
print(f"✅ Actually loaded: {read_files}")

# Print sections
if read_files:
    print("\n📦 Config sections loaded:")
    print(main_config.sections())

    if 'OPENSKY' in main_config:
        print("\n🔐 OPENSKY credentials:")
        print("USERNAME:", main_config.get('OPENSKY', 'USERNAME', fallback='(missing)'))
        print("PASSWORD:", main_config.get('OPENSKY', 'PASSWORD', fallback='(missing)'))
    else:
        print("\n❌ 'OPENSKY' section not found in config.ini")
else:
    print("❌ Could not load config.ini from expected path.")
