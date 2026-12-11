from __future__ import annotations

import io
from urllib.parse import urlencode

import pandas as pd
from bs4 import BeautifulSoup

from atmofetch._utils.network import fetch_text

_SOUNDING_URL = "https://weather.uwyo.edu/wsgi/sounding"

_SOUNDING_COLS = [
    "PRES",
    "HGHT",
    "TEMP",
    "DWPT",
    "RELH",
    "MIXR",
    "DRCT",
    "SKNT",
    "THTA",
    "THTE",
    "THTV",
]


def sounding_wyoming(
    wmo_id: int,
    yy: int,
    mm: int,
    dd: int,
    hh: int,
    minute: int = 0,
    bufr: bool = False,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Download atmospheric sounding data from the University of Wyoming.

    Parameters
    ----------
    wmo_id : WMO station ID.
    yy, mm, dd, hh : Year, month, day, hour of the sounding.
    minute : Minute (relevant for BUFR soundings only).
    bufr : If True, use BUFR format instead of TEMP.

    Returns
    -------
    Tuple of (profile_data, metadata).
        - profile_data: DataFrame with PRES, HGHT, TEMP, DWPT, RELH, MIXR, DRCT, SKNT, THTA, THTE, THTV
        - metadata: DataFrame with sounding metadata / instability indices
    """
    timestamp = f"{yy:04d}-{mm:02d}-{dd:02d} {hh:02d}:{minute if bufr else 0:02d}:00"
    query = urlencode(
        {
            "datetime": timestamp,
            "id": f"{wmo_id:05d}",
            "src": "BUFR" if bufr else "FM35",
            "type": "TEXT:LIST",
        }
    )
    url = f"{_SOUNDING_URL}?{query}"
    soup = BeautifulSoup(fetch_text(url), "html.parser")
    for section in soup.find_all("pre"):
        lines = section.get_text().splitlines()
        for i, line in enumerate(lines):
            if line.split()[:2] == ["PRES", "HGHT"]:
                break
        else:
            continue
        units = lines[i + 1].split() if i + 1 < len(lines) else []
        # Preserve the left padding; a blank field is a missing observation.
        data_lines = [
            line for line in lines[i + 1 :] if line[:7].strip() and line[:7].strip()[0].isdigit()
        ]
        if data_lines:
            break
    else:
        raise RuntimeError(f"No profile data found in sounding response from {url}")

    df = pd.read_fwf(
        io.StringIO("\n".join(data_lines)),
        widths=[7] * len(_SOUNDING_COLS),
        names=_SOUNDING_COLS,
    ).apply(pd.to_numeric, errors="coerce")
    if len(units) > 7 and units[7] == "m/s":
        df["SKNT"] = (df["SKNT"] * 1.9438).round(1)

    if bufr:
        # Keep the existing BUFR metadata column.
        headings = soup.find_all(["h1", "h2"])
        metadata = pd.DataFrame(
            {
                "bufr_metadata": [
                    tag.get_text(strip=True) for tag in headings if "Observations" in tag.get_text()
                ][:2]
            }
        )
    else:
        heading = soup.find(string=lambda value: value and value.strip() == "Sounding Indices")
        table = heading.parent.find_next("table") if heading and heading.parent else None
        records = []
        if table is not None:
            for row in table.find_all("tr"):
                cells = row.find_all("td")
                if len(cells) >= 3:
                    records.append(
                        {
                            "parameter": cells[1].get_text(" ", strip=True),
                            "value": cells[2].get_text(" ", strip=True),
                        }
                    )
        metadata = pd.DataFrame(records)
    return df, metadata
