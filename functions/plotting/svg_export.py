"""Compact SVGs: editable presentation, raster data, and shallow safe groups."""
from __future__ import annotations

from contextlib import contextmanager
from io import StringIO
import re
from xml.etree import ElementTree as ET

import matplotlib

SVG_DATA_DPI = 300
SVG_EXPORT_VERSION = "raster-data-editable-text-v1"
_SVG = "{http://www.w3.org/2000/svg}"
_AUTO_GROUP = re.compile(
    r"^(?:line2d|patch|text|xtick|ytick|PathCollection|LineCollection|PolyCollection)_\d+$"
)
_FRAGMENT = re.compile(r"#([A-Za-z_][\w:.-]*)")
ET.register_namespace("", _SVG[1:-1])
ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")


def simplify_svg_groups(svg: str) -> str:
    """Unwrap only inert automatic groups, retaining order and all SVG semantics."""
    root = ET.fromstring(svg)
    referenced = set()
    for node in root.iter():
        for value in node.attrib.values():
            referenced.update(_FRAGMENT.findall(value))
        if node.tag == _SVG + "style" and node.text:
            referenced.update(_FRAGMENT.findall(node.text))

    def visit(parent):
        for child in list(parent):
            visit(child)
            attributes = child.attrib
            identifier = attributes.get("id", "")
            inert = not attributes or (
                set(attributes) == {"id"}
                and _AUTO_GROUP.fullmatch(identifier)
                and identifier not in referenced
            )
            if child.tag == _SVG + "g" and inert and not (child.text or "").strip():
                index = list(parent).index(child)
                parent.remove(child)
                for offset, grandchild in enumerate(child):
                    parent.insert(index + offset, grandchild)
    visit(root)
    return ET.tostring(root, encoding="unicode", xml_declaration=True)


@contextmanager
def _raster_data(figure):
    """Rasterize data/derived annotations only; restore every artist on exit."""
    previous = []
    try:
        pending = list(figure.axes)
        seen = set()
        while pending:
            axes = pending.pop()
            if id(axes) in seen:
                continue
            seen.add(id(axes))
            pending.extend(axes.child_axes)
            # Axis ticks/grid/spines, title, axis labels and legend proxies live
            # outside these lists and remain native vectors/editable text.
            for artist in (*axes.lines, *axes.collections, *axes.patches, *axes.texts):
                previous.append((artist, artist.get_rasterized()))
                artist.set_rasterized(True)
        yield
    finally:
        for artist, rasterized in previous:
            artist.set_rasterized(rasterized)


def render_editable_svg(figure, **savefig_options) -> str:
    """Bake plotted values into embedded images without modifying plot data.

    Raster resolution is 300 dpi at the figure's physical dimensions. Existing
    artist order, clipping and transparency determine image boundaries; data
    layers are never reordered merely to merge images.
    """
    options = {"dpi": SVG_DATA_DPI, **savefig_options}
    output = StringIO()
    try:
        with matplotlib.rc_context({"svg.fonttype": "none", "svg.image_inline": True}), _raster_data(figure):
            figure.savefig(output, format="svg", **options)
        return simplify_svg_groups(output.getvalue())
    finally:
        output.close()
