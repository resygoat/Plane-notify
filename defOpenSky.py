import configparser
from opensky_api import OpenSkyApi

def pull_opensky(planes, main_config_path='./configs/config.ini'):
    """
    Pull OpenSky data for the given planes dictionary.
    planes: dict with ICAO keys mapped to Plane objects
    main_config_path: path to main config file
    Returns: (planeData, failed)
    """
    # Load main config
    main_config = configparser.ConfigParser()
    main_config.read(main_config_path)
    
    # Read OpenSky credentials from config, or None if "none"
    username = main_config.get('OPENSKY', 'USERNAME', fallback='none')
    password = main_config.get('OPENSKY', 'PASSWORD', fallback='none')
    username = None if username.lower() == 'none' else username
    password = None if password.lower() == 'none' else password

    api = OpenSkyApi(username=username, password=password)

    planeData = {}
    failed = []

    try:
        # For each plane ICAO, get flight info from OpenSky
        for icao in planes.keys():
            # Example: get flights from last 2 hours (unix timestamps)
            import time
            now = int(time.time())
            two_hours_ago = now - 7200
            
            flights = api.get_flights_by_aircraft(icao.lower(), two_hours_ago, now)
            if flights:
                planeData[icao] = flights
            else:
                failed.append(icao)
                
    except Exception as e:
        print(f"Error in pull_opensky: {e}")
        raise e

    return planeData, failed
