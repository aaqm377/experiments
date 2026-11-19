"""Read the existing plasmid-map index and resolve its original SVG files."""

from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

from .controller import PROJECT_ROOT


PLASMID_INDEX = (PROJECT_ROOT.parent / "Diagrams/Plasmids/skill-planning/outputs/generated-maps/index.html")


@dataclass(frozen=True)
class PlasmidMap:
    identifier: str
    name: str
    category: str
    search_text: str
    path: Path
    resources: tuple[tuple[str, Path], ...] = ()


RESOURCE_SUFFIXES = {
    "Assembly record": {".json"},
    "Render report": {".json"},
    "GenBank source": {".gb", ".gbk", ".genbank"},
    "Official reference": {".svg"},
}


class _IndexParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.section = ""
        self.heading = False
        self.article = None
        self.field = None
        self.rows = []
        self.link = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "section":
            self.section = ""
        elif tag == "h2" and self.article is None:
            self.heading = True
        elif tag == "article":
            self.article = {"category": self.section, "search": attrs.get("data-search", ""), "id": "", "name": "", "src": "", "links": []}
        elif self.article is not None:
            if tag == "h3":
                self.field = "id"
            elif tag == "p" and "name" in attrs.get("class", "").split():
                self.field = "name"
            elif tag == "img":
                self.article["src"] = attrs.get("src", "")
            elif tag == "a":
                self.link = [attrs.get("href", ""), ""]

    def handle_data(self, data):
        if self.heading:
            self.section += data
        elif self.link is not None:
            self.link[1] += data
        elif self.article is not None and self.field:
            self.article[self.field] += data

    def handle_endtag(self, tag):
        if tag == "h2":
            self.heading = False
            self.section = self.section.rsplit(" (", 1)[0].strip()
        elif tag in {"h3", "p"}:
            self.field = None
        elif tag == "a" and self.link is not None:
            self.article["links"].append(self.link)
            self.link = None
        elif tag == "article" and self.article is not None:
            self.rows.append(self.article)
            self.article = None


def discover_plasmid_maps(index_path: Path = PLASMID_INDEX) -> tuple[PlasmidMap, ...]:
    """Follow indexed local SVGs, preserving the index's categories and order."""
    index = Path(index_path).resolve()
    roots = (index.parent,)
    if index == PLASMID_INDEX.resolve():
        roots += (PLASMID_INDEX.parents[3].resolve(), (PROJECT_ROOT.parent / "Misc/Sequences").resolve())
    parser = _IndexParser()
    parser.feed(index.read_text(encoding="utf-8"))
    maps = []
    seen = set()
    for row in parser.rows:
        src = urlsplit(row["src"])
        name = unquote(src.path)
        if src.scheme or src.netloc or src.query or src.fragment or not name or Path(name).name != name or not name.lower().endswith(".svg"):
            raise ValueError(f"Invalid SVG path in plasmid index: {row['src']!r}")
        path = (index.parent / name).resolve()
        if path.parent != index.parent or not path.is_file():
            raise ValueError(f"Indexed plasmid SVG is missing or outside its folder: {name}")
        if path in seen:
            raise ValueError(f"Duplicate plasmid SVG in index: {name}")
        if not row["id"].strip() or not row["category"]:
            raise ValueError(f"Indexed plasmid is missing a name or section: {name}")
        seen.add(path)
        resources = []
        for href, label in row["links"]:
            label = label.strip()
            link = urlsplit(href)
            relative = Path(unquote(link.path))
            if (link.scheme or link.netloc or link.query or link.fragment or relative.is_absolute()
                    or relative.suffix.lower() not in RESOURCE_SUFFIXES.get(label, ())):
                continue
            resource = (index.parent / relative).resolve()
            if any(resource.is_relative_to(root) for root in roots) and resource.is_file():
                resources.append((label, resource))
        maps.append(PlasmidMap(row["id"].strip(), row["name"].strip(), row["category"],
                               row["search"], path, tuple(resources)))
    return tuple(maps)


def filter_plasmid_maps(maps, *, query="", category="All"):
    terms = query.casefold().split()
    return tuple(item for item in maps if (category == "All" or item.category == category)
                 and all(term in f"{item.identifier} {item.name} {item.search_text}".casefold() for term in terms))
