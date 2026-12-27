"""The colours of each quantity, as lists of colours from its lowest to its highest value (Canvas.cpt makes GMT colour
tables of them).

Velocities, slow to fast, have four tables to choose from (plots.velocity_colours), or a colour table file (.cpt); the
other quantities have one each, so that a figure can be told by its colours.
"""


def _table(text):
    return ["#" + c for c in text.split()]


VELOCITY = {
    # after Lü et al. (2025)
    "lu2025": _table(
        "e60000 ec0001 f70001 ff1700 ff3400 ff4e03 fe6b05 fd8502 ffa501 ffba03 ffc622 ffd04b ffda6f fee399 feedbb "
        "fef7df fefffd deffff bbfdff 97fdff 68ffff 47ffff 22feff 07fbff 01dbfd 00b5fc 0092fe 006eff 004bff 0023ff "
        "0003f3 0001d5 0000c8"
    ),
    # ColorBrewer
    "rdylbu": _table(
        "b91326 c62027 d62f27 de402e e65036 ef633f f57547 f8864f fa9b58 fdad60 fdbd6f feca7c fed889 fee597 feeda4 "
        "fff7b3 feffc0 f6fbd0 ecf8e2 e4f4f1 d6eef5 c7e7f1 b9e0ed a8d6e8 99cae1 8abeda 78b0d3 6ba2cb 5c90c2 4f81ba "
        "4471b2 3e5ea8 394fa1"
    ),
    # after Birkey et al. (2025)
    "birkey2025": _table(
        "fed4d6 ffc7c6 fbb6b2 fba7a5 fb8a82 f96b62 f85a53 ed5c4c f9794a fd9e4b ffbd59 fad468 f1e670 e7f584 d6fb95 "
        "b9fba0 9df5a8 87ebb5 7de8cf 6ee8e6 65e1f4 4bcbfc 3cbefe 22b2fb 1696f7 1477ea 0e4de5 0126dd 0018d3 010bc0 "
        "1506ab 210396 160181"
    ),
    "soft_rainbow": _table("b2182b ef6548 fdbb63 fff3a0 a6dba0 5ab4c5 3a7fbd 2b4a9b"),
}
CHANGE = _table("e6001a ff5a5a ffb4b4 ffffff b4c8ff 5a82ff 0032e6")  # signed: negative red, 0 white, positive blue
CORRELATION = CHANGE[::-1]  # wave forms: positive red
SPECTRUM = _table("ffffff cfe8f7 8ccdf5 d8ee50 ffee00 ff8c00 ee1100 7d0000")  # energies (Cheng et al. 2021)
RECORDS = [*SPECTRUM, "#e4dcdc"]  # power of the records: the largest values greyish white
RESOLUTION = _table("b40000 ff3200 ff7d00 ffe600 b4ff50 5affc8 1ee6ff 1e8cff 1e46ff 0a0ab4")  # short to long
ERROR = _table("00008f 0030ff 00a4ff 30f0d0 a0ff60 ffe600 ff7000 e60000 8f0000")  # small to large
COVERAGE = _table("ffffff e3eef9 c6dbef 9ecae1 6baed6 4292c6 2171b5 08519c 08306b")  # none to dense
ANISOTROPY = _table("2166ac 4393c3 92c5de d1e5f0 ffffff fff2b3 fdc766 f58a32 d73027")  # Vsh < Vsv to Vsh > Vsv
KERNEL = _table("8c8c8c c4c4c4 ffffff fdd0b5 fb8a5c e0392b 8c0a14")  # negative grey, 0 white, positive red
TERRAIN = _table("9cc78f c3d795 e6e3a8 d9c391 bfa283 a88f86 cdc6c3 f7f7f7")  # low to high ground
SHADE = _table("6f6f6f e9e9e9 ffffff")  # hill shading alone, under coloured maps

BLACK, GREY, LIGHT = "black", "gray50", "gray75"  # the result, the starting state, the single measurements
RED, BLUE = "#c00000", "#1f4e9c"  # lines told apart from black ones
LINES = ("#1f4e9c", "#e07b00", "#2a8c4a", "#8e44ad", "#c00000", "#17a2b8", "#8c6d31", "#d6569b")  # several of one kind


def velocity(cfg):
    """The colours plots.velocity_colours asks for: a list, or the path of a colour table file."""
    name = cfg["plots"]["velocity_colours"]
    return VELOCITY.get(name, name)
