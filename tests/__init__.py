from pathlib import Path

from swant.plotting import gmt


def figure_made(path):
    """Whether the figure is there; without GMT, whether it is not."""
    return Path(path).is_file() == bool(gmt.available())
