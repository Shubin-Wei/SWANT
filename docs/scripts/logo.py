"""The logo: the letters SWANT over a train of surface waves, from short to long wavelengths.

python docs/scripts/logo.py        writes docs/_static/logo/{logo-light,logo-dark,favicon}.svg
"""

from pathlib import Path

import numpy as np

LOGO = Path(__file__).parents[1] / "_static" / "logo"
BLUE, WHITE = "#1b3a6b", "#ffffff"
LETTERS = (  # 200 wide, 42 high, from (76.3, 13.8)
    "M91.03 55.76C100.36 55.76 105.87 50.14 105.87 43.54C105.87 37.7 102.65 34.59 97.74 32.57L92.44 30.33C89.01 28.97 "
    "86.17 27.93 86.17 25.04C86.17 22.37 88.41 20.78 91.95 20.78C95.28 20.78 97.96 21.98 100.52 24.11L104.61 19.04"
    "C101.34 15.71 96.65 13.85 91.95 13.85C83.77 13.85 77.98 18.93 77.98 25.53C77.98 31.43 82.08 34.7 86.17 36.39"
    "L91.57 38.68C95.17 40.21 97.63 41.14 97.63 44.14C97.63 46.98 95.39 48.78 91.19 48.78C87.64 48.78 83.82 46.98 "
    "80.93 44.3L76.29 49.87C80.22 53.64 85.62 55.76 91.03 55.76ZM119.34 55H129.21L133.64 35.03C134.29 31.86 134.84 "
    "28.75 135.38 25.64H135.6C136.09 28.75 136.69 31.86 137.35 35.03L141.88 55H151.92L159.39 14.56H151.75L148.53 34.32"
    "C147.93 38.52 147.33 42.83 146.73 47.2H146.46C145.59 42.83 144.77 38.47 143.89 34.32L139.26 14.56H132.33L127.63 "
    "34.32C126.76 38.52 125.89 42.83 125.07 47.2H124.85C124.25 42.83 123.59 38.57 122.99 34.32L119.77 14.56H111.59Z"
    "M176.74 33.94C177.94 29.73 179.14 25.15 180.17 20.73H180.45C181.59 25.1 182.68 29.73 183.94 33.94L185.14 38.36"
    "H175.53ZM162.77 55H170.95L173.79 44.63H186.89L189.72 55H198.18L185.19 14.56H175.7ZM205.43 55H213.07V38.79"
    "C213.07 34.15 212.47 29.08 212.09 24.71H212.36L216.45 33.39L228.13 55H236.32V14.56H228.68V30.72C228.68 35.3 "
    "229.33 40.65 229.71 44.85H229.44L225.4 36.12L213.67 14.56H205.43ZM256.82 55H264.9V21.33H276.36V14.56H245.47V21.33"
    "H256.82Z"
)


def wave(x0, x1, y, height, shortest, longest, edge):
    """A wave whose wavelength grows evenly from shortest to longest between x0 and x1, faded over edge at both ends."""
    x = np.linspace(x0, x1, 400)
    growth = (longest - shortest) / (x1 - x0)
    cycles = np.log(1 + growth * (x - x0) / shortest) / growth  # the integral of 1 / wavelength
    fade = np.sin(np.pi / 2 * np.clip(np.minimum(x - x0, x1 - x) / edge, 0, 1)) ** 2
    return "M" + "L".join("%.1f %.1f" % p for p in zip(x, y - height * fade * np.sin(2 * np.pi * cycles)))


def logo(colour):
    train = wave(76.5, 276, 72, 9.5, 6, 46, 30)
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="74 11 205 74" role="img" aria-label="SWANT">\n'
        '  <path fill="%s" d="%s"/>\n'
        '  <path fill="none" stroke="%s" stroke-width="2.6" stroke-linejoin="round" stroke-linecap="round" d="%s"/>\n'
        "</svg>\n" % (colour, LETTERS, colour, train)
    )


def favicon():
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" role="img" aria-label="SWANT">\n'
        '  <rect width="64" height="64" rx="12" fill="%s"/>\n'
        '  <path fill="none" stroke="%s" stroke-width="5" stroke-linejoin="round" stroke-linecap="round" d="%s"/>\n'
        "</svg>\n" % (BLUE, WHITE, wave(9, 55, 32, 15, 9, 32.7, 1))
    )


if __name__ == "__main__":
    for name, text in ("logo-light", logo(BLUE)), ("logo-dark", logo(WHITE)), ("favicon", favicon()):
        (LOGO / (name + ".svg")).write_text(text)
