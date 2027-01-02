"""From the PDF of a figure to the SVG of the website: lines and text stay vector, pictures inside (relief, colours) get
the resolution a page can show, twice that of its 800 pixels, and are stored as JPEG where nothing is transparent."""

import base64
import io
import re
import subprocess

import numpy as np
from PIL import Image

PAGE = 800  # width of a figure on a page, pixels
SCALE = 1.6  # pixels of the page for a point of the figure: its text is then a little smaller than that of the page

IMAGE = re.compile(r'<image id="([^"]+)"([^>]*?)xlink:href="data:image/[a-z]+;base64,([^"]*)"')


def sized(text):
    """An SVG with its size in pixels; one that has it already is left as it is."""
    return re.sub(
        r"<svg[^>]*>",
        lambda m: re.sub(
            r'((?:width|height)=")([\d.]+)(?:pt)?"', lambda n: '%s%.0fpx"' % (n[1], SCALE * float(n[2])), m[0]
        ),
        text,
        count=1,
    )


def svg(pdf, to):
    """pdf -> the file to, with its size in kB printed."""
    to.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["pdftocairo", "-svg", str(pdf), str(to)], check=True)
    text = to.read_text()
    points = float(re.search(r'viewBox="0 0 ([\d.]+)', text)[1])

    def smaller(m):
        name, rest, data = m.groups()
        image = Image.open(io.BytesIO(base64.b64decode(data)))
        # points per pixel, from the place where the image is used
        used = re.search(r'xlink:href="#%s" transform="matrix\(([^)]*)\)' % re.escape(name), text)
        shown = np.hypot(*map(float, re.split("[ ,]+", used[1].strip())[:2])) if used else points / image.width
        width = min(image.width, int(np.ceil(2 * PAGE * shown * image.width / points)))
        if width < image.width:
            image = image.resize((width, max(1, round(image.height * width / image.width))), Image.LANCZOS)
        out = io.BytesIO()
        opaque = "A" not in image.getbands() and image.mode in ("L", "RGB")
        image.save(out, "JPEG", quality=88) if opaque else image.save(out, "PNG", optimize=True)
        kind = "jpeg" if opaque else "png"
        return '<image id="%s"%spreserveAspectRatio="none" xlink:href="data:image/%s;base64,%s"' % (
            name, rest, kind, base64.b64encode(out.getvalue()).decode())  # fmt: skip

    text = re.sub(r' d="[^"]*"', lambda m: re.sub(r"(\.\d\d)\d+", r"\1", m[0]), text)  # 0.01 point is enough
    to.write_text(sized(IMAGE.sub(smaller, text)))
    print("%s  %d kB" % (to, to.stat().st_size // 1000))
