"""Regression cases from the 4.2.0 review not covered by the existing tests."""

from unittest.mock import Mock

import h5py
import numpy as np
import pytest

from swant import clean, config, correlate, psd, stations
from swant.plotting import cc_figures, gmt, kernels_figure, maps, maps_figures, sections, source_figures
from swant.step import Step
from tests.test_resolution_figures import Results


def test_the_default_psd_band_does_not_require_a_frequency_interval():
    cfg = config.defaults()
    cfg["clean"]["fs_hz"] = 0.02
    assert psd.band(cfg) == (psd.LOWEST / psd.SEGMENT, 0.008)


def test_a_direction_only_source_does_not_extend_the_map_to_zero(tmp_path, monkeypatch):
    (tmp_path / "bands.csv").write_text("band,fmin_hz,fmax_hz\n1,1,2\n")
    (tmp_path / "sources.csv").write_text("band,place,lon,lat,azimuth_deg\n1,direction,,,45\n")
    lon, lat = np.array([9.99, 10.01, 9.99, 10.01]), np.array([19.99, 19.99, 20.01, 20.01])
    with h5py.File(tmp_path / "maps.h5", "w") as h:
        h["lon"], h["lat"], h["middle_lon_lat"] = lon, lat, [10.0, 20.0]
        band = h.create_group("band1")
        band["axis_km"], band["b"] = np.linspace(-10, 10, 5), np.ones((5, 5))
    drawn = []
    monkeypatch.setattr(maps, "panels", lambda *args, **kwargs: drawn.append(kwargs["region"]))
    source_figures.make(config.defaults(), Results(tmp_path))
    np.testing.assert_allclose(drawn[0], gmt.region(lon, lat, pad=source_figures.AROUND))


def test_clean_removes_spectra_of_a_day_with_no_valid_samples(tmp_path, monkeypatch):
    from obspy import Trace, UTCDateTime

    raw = tmp_path / "raw"
    raw.mkdir()
    table = tmp_path / "stations.csv"
    table.write_text("station,longitude,latitude\nA,10,20\nB,10.1,20.1\n")
    for name in ("A", "B"):
        trace = Trace(np.arange(5, dtype=np.float32))
        trace.stats.update(
            dict(station=name, network="XX", channel="BHZ", sampling_rate=1.0, starttime=UTCDateTime("2024-01-01"))
        )
        trace.write(str(raw / (name + ".mseed")), format="MSEED")
    out = tmp_path / "out"
    data = out / "1_clean" / "data"
    (data / "psd").mkdir(parents=True)
    previous = data / "psd" / "2024-01-01.h5"
    # These are derived files from a previous run; even when its day vanishes they have to be removed.
    with h5py.File(previous, "w") as h:
        h["stations"] = np.array(["A", "B"], "S")
    (data / "spectra.csv").write_text("station,day,frequency_hz,before_db,after_db\nA,2024-01-01,0.1,0,0\n")
    cfg = config.from_dict(
        dict(output_dir=str(out), cores=1, data=dict(raw_dir=str(raw), station_file=str(table)), clean=dict(fs_hz=1))
    )
    monkeypatch.setattr(Step, "draw", lambda self: None)
    clean.run(cfg)
    assert list((data / "days").glob("*.h5")) == []
    assert not previous.exists() and not (data / "spectra.csv").exists()


def test_correlation_image_axis_includes_the_last_distance_bin(monkeypatch):
    panel = Mock()
    panel.at = {}
    bounds = []
    monkeypatch.setattr(cc_figures, "Panel", lambda x, y, *args: bounds.append(y) or panel)
    monkeypatch.setattr(cc_figures, "legend", lambda *args, **kwargs: None)
    monkeypatch.setattr(gmt, "draw", lambda cfg, make, *args, **kwargs: make(Mock(), None))
    part = dict(t=np.arange(3.0), image=np.ones((200, 3)), width=0.5, at=np.array([1, 99.1]))
    cc_figures.sections({}, {"ZZ": part}, (3, 1), "", "", True)
    assert bounds == [(0, 100.0)]


def test_kernel_sections_reach_the_bottom_of_the_last_layer(tmp_path, monkeypatch):
    z = np.array([0.0, 1.0, 3.0])
    lon, lat = 10 + 0.01 * np.arange(-6, 7), 20 + 0.01 * np.arange(-6, 7)
    names = "lon,lat,depth_km,horizontal_resolution_km,depth_centre_km,depth_thickness_km"
    np.savetxt(
        tmp_path / "resolution.csv", [(10, 20, k, 1.5, k + 0.5, 1) for k in z], delimiter=",", header=names, comments=""
    )
    with h5py.File(tmp_path / "centre_kernels.h5", "w") as h:
        h["lon"], h["lat"], h["depth_km"], h["node_lon_lat"] = lon, lat, z, (10.0, 20.0)
        h["layer_km"] = [0.5, 1.5, 3.0]
        h["kernels"] = np.broadcast_to(np.eye(3)[:, :, None, None], (3, 3, len(lon), len(lat)))
    station_map = {str(k): dict(lon=10 + k * 0.01, lat=20) for k in range(-3, 4)}
    cfg = config.defaults()
    cfg["data"]["array"] = "line"
    panels, frames = [], []
    monkeypatch.setattr(gmt, "draw", lambda cfg, make, *args, **kwargs: make(Mock(), None))
    monkeypatch.setattr(
        sections,
        "picture",
        lambda cv, r, cpt, length, wide, tall, zmax, *args, **kw: panels.append((r.model[-2][-1], zmax)),
    )
    monkeypatch.setattr(sections, "ends", lambda *args, **kwargs: None)
    monkeypatch.setattr(kernels_figure, "outline", lambda fig, ellipse, node, frame: frames.append(frame["region"][-1]))
    kernels_figure.draw(cfg, str(tmp_path), station_map, "")
    assert panels and all(p == (5.0, 5.0) for p in panels) and frames == [5.0] * len(panels)


def test_a_single_period_is_drawn_as_a_band(tmp_path, monkeypatch):
    lon, lat = (v.ravel() for v in np.meshgrid(np.arange(3.0) * 0.01, np.arange(3.0) * 0.01))
    table = np.rec.fromarrays([lon, lat, np.ones(9), 2 + lon, np.ones(9)], names="lon,lat,period_s,v_kms,resolution_km")
    sta = {"A": dict(lon=0, lat=0), "B": dict(lon=0.02, lat=0.02)}
    cfg = config.defaults()
    cfg["data"]["array"] = "line"
    drawn = []
    monkeypatch.setattr(maps_figures, "sections", lambda cfg, rows, *args, **kwargs: drawn.append(rows[0].model))
    maps_figures.period_section(cfg, Results(tmp_path), table, "phase", sta)
    _, _, depth, value = drawn[0]
    np.testing.assert_array_equal(depth, [0, 1])
    np.testing.assert_array_equal(value[..., 0], value[..., 1])


def test_a_single_depth_has_no_vertical_section(monkeypatch):
    sta = {"A": dict(lon=0, lat=0), "B": dict(lon=0.02, lat=0.02)}
    cfg = config.defaults()
    cfg["data"]["array"] = "line"
    axis = np.linspace(0, 0.02, 3)
    model = axis, axis, np.array([0.0]), np.full((3, 3, 1), 2.0)
    row = sections.Section(("A", (0, 0), (0.02, 0.02)), model, None, (1, 3), "Vs")
    said = []
    monkeypatch.setattr(
        gmt, "draw", lambda *args, **kwargs: pytest.fail("cannot draw a section with zero depth extent")
    )
    assert sections.sections(cfg, [row], sta, "section", log=said.append) is None
    assert "one depth" in said[0]


def test_cc_can_exclude_a_station_without_clean_data(tmp_path, monkeypatch):
    table = tmp_path / "stations.csv"
    table.write_text("station,longitude,latitude\nA,10,20\nB,10.1,20.1\nC,10.2,20\n")
    data = tmp_path / "1_clean" / "data"
    (data / "days").mkdir(parents=True)
    (data.parent / "params.yaml").write_text("data:\n  exclude_stations: []\n")
    used = data / "stations_used.csv"
    stations.write_csv(str(used), {name: dict(lon=10 + k * 0.1, lat=20, elev=0) for k, name in enumerate(("A", "B"))})
    with h5py.File(data / "days" / "2024-01-01.h5", "w") as h:
        h.attrs["fs"] = 1.0
    cfg = config.from_dict(dict(output_dir=str(tmp_path), data=dict(station_file=str(table), exclude_stations=["C"])))
    monkeypatch.setattr(correlate, "need", lambda *args: str(used))
    assert correlate.cleaned(cfg)[1] == ["A", "B"]


@pytest.mark.parametrize("lines", ["A", [[1, 2, 3]], [[1, 2, 1, 2]], [[1, 2, 3, "x"]]])
def test_section_lines_need_two_ends(lines):
    with pytest.raises(config.ConfigError, match="plots.section_lines"):
        config.from_dict({"plots": {"section_lines": lines}})
