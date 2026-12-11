"""AtmoFetch - Download meteorological data from publicly available repositories.

Data sources:
- OGIMET (ogimet.com) — SYNOP station data (hourly & daily)
- University of Wyoming — atmospheric vertical profiling (sounding) data
- NOAA — Integrated Surface Hourly (ISH) and Mauna Loa CO2 data
"""

from atmofetch._utils.distance import spheroid_dist
from atmofetch.noaa import meteo_noaa_co2, meteo_noaa_hourly, nearest_stations_noaa
from atmofetch.ogimet import (
    meteo_ogimet,
    nearest_stations_ogimet,
    ogimet_daily,
    ogimet_hourly,
    stations_ogimet,
)
from atmofetch.wyoming import sounding_wyoming

__version__ = "0.1.0"

__all__ = [
    "meteo_noaa_co2",
    "meteo_noaa_hourly",
    "meteo_ogimet",
    "nearest_stations_noaa",
    "nearest_stations_ogimet",
    "ogimet_daily",
    "ogimet_hourly",
    "sounding_wyoming",
    "spheroid_dist",
    "stations_ogimet",
]
