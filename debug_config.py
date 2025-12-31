import configparser
import os

# Test main config
main_config = configparser.ConfigParser()
files_read = main_config.read('./configs/config.ini')
print(f"Main config files read: {files_read}")
print(f"Main config sections: {main_config.sections()}")

if 'DATA' in main_config.sections():
    print(f"Main config DATA_LOSS_MINS: {main_config.get('DATA', 'DATA_LOSS_MINS')}")
else:
    print("No DATA section in main config!")

# Test plane config
plane_config = configparser.ConfigParser()
plane_files_read = plane_config.read('./configs/kylie.ini')
print(f"Plane config files read: {plane_files_read}")
print(f"Plane config sections: {plane_config.sections()}")
