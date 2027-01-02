"""The colours of each quantity, as lists of colours from its lowest to its highest value (Canvas.cpt makes GMT colour
tables of them).

Each quantity has one table, so that a figure can be told by its colours.
"""


def _table(text):
    return ["#" + c for c in text.split()]


VELOCITY = _table(  # slow to fast, after Lü et al. (2025)
    "e60000 ec0001 f70001 ff1700 ff3400 ff4e03 fe6b05 fd8502 ffa501 ffba03 ffc622 ffd04b ffda6f fee399 feedbb fef7df "
    "fefffd deffff bbfdff 97fdff 68ffff 47ffff 22feff 07fbff 01dbfd 00b5fc 0092fe 006eff 004bff 0023ff 0003f3 0001d5 "
    "0000c8"
)
CHANGE = _table("e6001a ff5a5a ffb4b4 ffffff b4c8ff 5a82ff 0032e6")  # signed: negative red, 0 white, positive blue
CORRELATION = CHANGE[::-1]  # wave forms: positive red
SPECTRUM = _table("ffffff cfe8f7 8ccdf5 d8ee50 ffee00 ff8c00 ee1100 7d0000")  # energies (Cheng et al. 2021)
RECORDS = [*SPECTRUM, "#e4dcdc"]  # power of the records: the largest values greyish white
RESOLUTION = _table("b40000 ff3200 ff7d00 ffe600 b4ff50 5affc8 1ee6ff 1e8cff 1e46ff 0a0ab4")  # short to long
ERROR = _table("00008f 0030ff 00a4ff 30f0d0 a0ff60 ffe600 ff7000 e60000 8f0000")  # small to large
COVERAGE = _table("ffffff d9d9d9 a6a6a6 6e6e6e 303030")  # none to dense
ANISOTROPY = _table("0a2fa8 2f62e0 8fb0f5 ffffff f7a08c e03a24 a80c0c")  # Vsh < Vsv to Vsh > Vsv
KERNEL = _table("8c8c8c c4c4c4 ffffff fdd0b5 fb8a5c e0392b 8c0a14")  # negative grey, 0 white, positive red
TERRAIN = _table("9cc78f c3d795 e6e3a8 d9c391 bfa283 a88f86 cdc6c3 f7f7f7")  # low to high ground
SHADE = _table("6f6f6f e9e9e9 ffffff")  # hill shading alone, under coloured maps

BLACK, GREY, LIGHT = "black", "gray50", "gray75"  # the result, the starting state, the single measurements
ARRIVALS = "#fde9b8"  # the times at which surface waves are expected
RED, BLUE = "#c00000", "#1f4e9c"  # lines told apart from black ones
LINES = ("#1f4e9c", "#e07b00", "#2a8c4a", "#8e44ad", "#c00000", "#17a2b8", "#8c6d31", "#d6569b")  # several of one kind
