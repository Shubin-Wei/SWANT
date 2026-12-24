"""Figures of step 1 (1_clean/figures):

stations.png      all table stations, distinguishing those with cleaned data
"""

from .. import stations as ST
from . import maps, style


def make(cfg, step):
    style.apply()
    sta = ST.read_csv(step.path("stations_used.csv"))
    try:
        unused = {name: s for name, s in ST.read_table(cfg["data"]["station_file"]).items() if name not in sta}
        maps.station_map(cfg, sta, step.fig("stations"), step.say, unused=unused)
    except Exception as exc:  # a missing map must not stop the step: the numbers are written
        step.say("  stations map not drawn: %s" % exc)
