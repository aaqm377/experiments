"""Read-only gallery for SVGs owned by the plasmid diagram project."""

from html import escape

import marimo as mo


def render_plasmid_gallery(maps, *, total, search, category, refresh, error=None):
    if error:
        gallery = mo.callout(f"Cannot open the plasmid map index: {error}", kind="warn")
    elif not maps:
        gallery = mo.md("No indexed plasmid maps match these filters.")
    else:
        sections = []
        for group in dict.fromkeys(item.category for item in maps):
            cards = []
            for item in (entry for entry in maps if entry.category == group):
                image = mo.image(item.path, alt=f"Plasmid map: {item.identifier} {item.name}",
                                 width="100%", height="320px", style={"object-fit": "contain"})
                cards.append('<article style="border:1px solid #d1d5db;border-radius:.5rem;padding:1rem;min-width:0;">'
                             f'<strong>{escape(item.identifier)}</strong><p style="overflow-wrap:anywhere">{escape(item.name)}</p>'
                             f'{image.text}</article>')
            sections.append(mo.Html(f'<h3>{escape(group)}</h3><div style="display:grid;grid-template-columns:'
                                    f'repeat(auto-fit,minmax(min(100%,320px),1fr));gap:1rem">{"".join(cards)}</div>'))
        gallery = mo.vstack(sections, gap=1)
    return mo.vstack([
        mo.md("## Plasmid Hub\nBrowse the diagrams in the Plasmid Map Index."),
        mo.hstack([search, category, refresh], widths=[4, 2, 1], align="end", wrap=True),
        mo.md(f"**{len(maps)} of {total} indexed maps**"), gallery,
    ], gap=1)
