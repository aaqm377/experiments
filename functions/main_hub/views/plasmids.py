"""Read-only gallery for SVGs owned by the plasmid diagram project."""

from html import escape
from urllib.parse import urlencode

import marimo as mo
from marimo._output.data.data import any_data


def _file_url(path):
    return any_data(path.read_bytes(), ext=path.suffix[1:]).url


def _link(url, label):
    return f'<a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">{label}</a>'


def _card(item):
    try:
        url = _file_url(item.path)
    except OSError:
        return f"<article><strong>{escape(item.identifier)}</strong><p>SVG unavailable. Refresh maps to reload the index.</p></article>"

    alt = escape(f"Open full-size map for {item.identifier} {item.name}", quote=True)
    image = f'<img src="{escape(url, quote=True)}" alt="{alt}" loading="lazy" style="width:100%;height:320px;object-fit:contain">'
    links = [_link(url, "Editable SVG")]
    for label, path in item.resources:
        try:
            href = _file_url(path)
        except OSError:
            continue
        if label == "GenBank source":
            href += "?" + urlencode({"download": "1", "filename": path.name})
        links.append(_link(href, escape(label)))
    return ('<article style="border:1px solid #d1d5db;border-radius:.5rem;padding:1rem;min-width:0;">'
            f'<strong>{escape(item.identifier)}</strong><p style="overflow-wrap:anywhere">{escape(item.name)}</p>'
            f'{_link(url, image)}<p>{" · ".join(links)}</p></article>')


def render_plasmid_gallery(maps, *, total, search, category, refresh, error=None):
    if error:
        gallery = mo.callout(f"Cannot open the plasmid map index: {error}", kind="warn")
    elif not maps:
        gallery = mo.md("No indexed plasmid maps match these filters.")
    else:
        sections = []
        for group in dict.fromkeys(item.category for item in maps):
            cards = [_card(item) for item in maps if item.category == group]
            sections.append(mo.Html(f'<h3>{escape(group)}</h3><div style="display:grid;grid-template-columns:'
                                    f'repeat(auto-fit,minmax(min(100%,320px),1fr));gap:1rem">{"".join(cards)}</div>'))
        gallery = mo.vstack(sections, gap=1)
    return mo.vstack([
        mo.md("## Plasmid Hub\nBrowse the diagrams in the Plasmid Map Index."),
        mo.hstack([search, category, refresh], widths=[4, 2, 1], align="end", wrap=True),
        mo.md(f"**{len(maps)} of {total} indexed maps**"), gallery,
    ], gap=1)
