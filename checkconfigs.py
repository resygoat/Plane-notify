import os
import configparser

config_folder = './configs'
all_good = True

for filename in os.listdir(config_folder):
    if filename.endswith('.ini'):
        filepath = os.path.join(config_folder, filename)
        config = configparser.ConfigParser()
        config.read(filepath)

        if not config.has_section('DATA'):
            print(f"❌ {filename}: Missing [DATA] section")
            all_good = False
        else:
            if not config.has_option('DATA', 'ICAO'):
                print(f"❌ {filename}: Missing ICAO key in [DATA] section")
                all_good = False
            else:
                icao = config.get('DATA', 'ICAO')
                if not icao.strip():
                    print(f"❌ {filename}: ICAO key is empty in [DATA] section")
                    all_good = False
                else:
                    print(f"✅ {filename}: ICAO = {icao}")

if all_good:
    print("\nAll config files have a [DATA] section with a valid ICAO key!")
else:
    print("\nPlease fix the above issues before running the main script.")
