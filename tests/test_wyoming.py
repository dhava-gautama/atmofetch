from urllib.parse import parse_qs, urlsplit

import pytest

from atmofetch import sounding_wyoming


def _profile_line(*columns):
    return "".join(f"{value:>7}" for value in columns)


@pytest.mark.parametrize(
    ("bufr", "source", "expected_minute"),
    [(False, "FM35", "00"), (True, "BUFR", "30")],
)
def test_download_modern_sounding(monkeypatch, bufr, source, expected_minute):
    url_calls = []
    html = "\n".join(
        [
            "<h1>Observations for Station 45004</h1>",
            "<pre>",
            "----",
            "   PRES   HGHT   TEMP   DWPT   RELH   MIXR   DRCT   SPED   THTA   THTE   THTV",
            "    hPa      m      C      C      %   g/kg    deg    m/s      K      K      K",
            "----",
            _profile_line(
                "992.0", "66", "27.2", "", "92", "21.51", "135", "2.0", "301.0", "364.7", "304.9"
            ),
            _profile_line(
                "100.0",
                "16793",
                "-81.6",
                "-86.7",
                "43",
                "",
                "66",
                "10.7",
                "369.9",
                "369.9",
                "369.9",
            ),
            "</pre>",
            "<h3>Sounding Indices</h3>",
            (
                "<table><tr><td>SLAT</td><td>Station Latitude</td><td>22.31</td>"
                "<td>degrees_north</td></tr></table>"
            ),
        ]
    )

    def fake_fetch(url):
        url_calls.append(urlsplit(url))
        return html

    monkeypatch.setattr("atmofetch.wyoming.sounding.fetch_text", fake_fetch)
    profile, metadata = sounding_wyoming(45004, 2023, 7, 17, 12, minute=30, bufr=bufr)
    assert len(url_calls) == 1
    url = url_calls[0]
    assert (url.scheme, url.netloc, url.path) == (
        "https",
        "weather.uwyo.edu",
        "/wsgi/sounding",
    )
    assert parse_qs(url.query) == {
        "datetime": [f"2023-07-17 12:{expected_minute}:00"],
        "id": ["45004"],
        "src": [source],
        "type": ["TEXT:LIST"],
    }
    assert profile["PRES"].tolist() == [992.0, 100.0]
    assert profile["HGHT"].tolist() == [66, 16793]
    assert profile["DWPT"].isna().tolist() == [True, False]
    assert profile["MIXR"].isna().tolist() == [False, True]
    assert profile["SKNT"].tolist() == [3.9, 20.8]
    if bufr:
        assert metadata["bufr_metadata"].tolist() == ["Observations for Station 45004"]
    else:
        assert metadata.to_dict("records") == [{"parameter": "Station Latitude", "value": "22.31"}]


def test_missing_profile(monkeypatch):
    monkeypatch.setattr("atmofetch.wyoming.sounding.fetch_text", lambda url: "<p>No data</p>")
    with pytest.raises(RuntimeError, match="No profile data"):
        sounding_wyoming(45004, 2023, 7, 17, 12)
