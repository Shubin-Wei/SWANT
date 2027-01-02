"""SWANT, Surface-Wave Ambient Noise Tomography: from continuous records to a 3-D Vs model, for local dense arrays to
regional networks.

Four steps, run one after the other and checked in between (docs/tutorials/regional.md):
    swant clean  station-days cut from the records, cleaned and decimated
    swant cc     cross-correlation of every station pair and its stack
    swant disp   reference curve and two-station phase velocities of Rayleigh or Love waves
    swant inv    1-D starting model and 3-D direct inversion of the travel times (Fang et al. 2015)
and the resolution test  swant checker.
"""

__version__ = "1.0.0"
