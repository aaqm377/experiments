"""The plasmid gallery follows indexed diagrams without copying them."""

from pathlib import Path
import tempfile
import unittest

from functions.main_hub.plasmid_browser import discover_plasmid_maps, filter_plasmid_maps


class PlasmidBrowserTests(unittest.TestCase):
    def test_index_groups_search_and_reads_original_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "A [1].svg").write_text('<svg xmlns="http://www.w3.org/2000/svg"/>')
            (root / "B.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg"/>')
            (root / "A.json").write_text('{}')
            index = root / "index.html"
            index.write_text('''<section><h2>Fully Cloned (1)</h2><article data-search="p01 red">
              <h3>p01</h3><p class="name">Red construct</p><img src="A%20%5B1%5D.svg">
              <a href="A.json">Assembly record</a>
              <a href="../outside.json">Render report</a></article></section>
              <section><h2>Pending Assemblies (1)</h2><article data-search="p02 blue">
              <h3>p02</h3><p class="name">Blue construct</p><img src="B.svg"></article></section>''')
            maps = discover_plasmid_maps(index)
            self.assertEqual([m.category for m in maps], ["Fully Cloned", "Pending Assemblies"])
            self.assertEqual(maps[0].path, (root / "A [1].svg").resolve())
            self.assertEqual(maps[0].resources, (("Assembly record", (root / "A.json").resolve()),))
            self.assertEqual([m.identifier for m in filter_plasmid_maps(maps, query="RED p01")], ["p01"])
            self.assertEqual([m.identifier for m in filter_plasmid_maps(maps, category="Pending Assemblies")], ["p02"])
            import marimo as mo
            from functions.main_hub.views.plasmids import render_plasmid_gallery
            panel = render_plasmid_gallery(maps, total=len(maps), search=mo.md("search"),
                                           category=mo.md("category"), refresh=mo.md("refresh"))
            self.assertEqual(panel.text.count("<img"), 2)
            self.assertIn("Fully Cloned", panel.text)
            self.assertIn("Pending Assemblies", panel.text)
            self.assertIn('target="_blank"', panel.text)
            self.assertIn("Assembly record</a>", panel.text)
            self.assertNotIn("Render report</a>", panel.text)
            self.assertEqual(sorted(p.name for p in root.iterdir()), ["A [1].svg", "A.json", "B.svg", "index.html"])

    def test_rejects_remote_or_escaping_svg_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            index = Path(tmp) / "index.html"
            for src in ("../outside.svg", "https://example.com/image.svg"):
                index.write_text(f'<section><h2>Maps (1)</h2><article><h3>X</h3><img src="{src}"></article></section>')
                with self.subTest(src=src), self.assertRaises(ValueError):
                    discover_plasmid_maps(index)


if __name__ == "__main__":
    unittest.main()
