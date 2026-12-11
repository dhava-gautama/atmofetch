import gzip

import httpx
import pandas as pd


class TestMeteoNoaaHourly:
    def test_import(self):
        from atmofetch.noaa.hourly import meteo_noaa_hourly

        assert callable(meteo_noaa_hourly)

    def test_archive_path_and_fm12_filter(self, monkeypatch):
        from atmofetch import meteo_noaa_hourly
        from atmofetch.noaa import hourly as mod

        synop = b"0290037720999992023010100004+51483-000450FM-12+002599999V0202101N007710057019N025000199+01201+00901100311"
        metar = synop.replace(b"FM-12", b"FM-15")
        calls = []

        def fake_download(url):
            calls.append(url)
            return gzip.compress(synop + b"\n" + metar + b"\n")

        monkeypatch.setattr(mod, "download", fake_download)
        data = meteo_noaa_hourly("037720-99999", year=2023)
        assert calls == ["https://noaa-isd-pds.s3.amazonaws.com/data/2023/037720-99999-2023.gz"]
        assert len(data) == 1
        assert data.loc[0, "date"] == pd.Timestamp("2023-01-01", tz="UTC")
        assert data.loc[0, "t2m"] == 12
        assert data.loc[0, "lon"] == -0.45
        assert len(meteo_noaa_hourly("037720-99999", year=2023, fm12=False)) == 2

    def test_non_gzip_archive_response_is_skipped(self, monkeypatch, caplog):
        from atmofetch.noaa import hourly as mod

        monkeypatch.setattr(mod, "download", lambda url: b"<html>not an archive</html>")
        assert mod.meteo_noaa_hourly("037720-99999", year=2023).empty
        assert "Invalid or empty NOAA ISD archive file" in caplog.text

    def test_year_after_archive_cutoff_skips_download(self, monkeypatch, caplog):
        from atmofetch.noaa import hourly as mod

        calls = []
        monkeypatch.setattr(mod, "download", calls.append)
        assert mod.meteo_noaa_hourly("037720-99999", year=2026).empty
        assert not calls
        assert "use NOAA GHCNh" in caplog.text

    def test_empty_on_bad_station(self, monkeypatch):
        from atmofetch.noaa import hourly as mod

        def fake_download(url):
            raise httpx.ConnectError("unavailable")

        monkeypatch.setattr(mod, "download", fake_download)
        from atmofetch.noaa.hourly import meteo_noaa_hourly

        result = meteo_noaa_hourly(station="000000-00000", year=1900)
        assert isinstance(result, pd.DataFrame)
        assert result.empty


class TestMeteoNoaaCo2:
    def test_import(self):
        from atmofetch.noaa.co2 import meteo_noaa_co2

        assert callable(meteo_noaa_co2)


class TestNearestStationsNoaa:
    def test_import(self):
        from atmofetch.noaa.stations import nearest_stations_noaa

        assert callable(nearest_stations_noaa)
