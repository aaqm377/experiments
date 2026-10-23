"""SVG labels remain text without changing marks or global/PDF settings."""
from io import StringIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock
from xml.etree import ElementTree as ET

import matplotlib
import matplotlib.pyplot as plt
from functions.plotting.plotting_functions import save_figure_pdf_and_svg
from functions.plotting.plot_recipes import recipe_from_matplotlib
from functions.main_hub.plot_recipe_adapter import render_plot_recipe_svg

NS = {'svg': 'http://www.w3.org/2000/svg'}


class EditableSvgTextTests(unittest.TestCase):
    def setUp(self):
        self.figure, axes = plt.subplots()
        axes.plot([0, 1, 2], [1, 3, 2], label='Sample A', marker='o')
        axes.set(title='Editable title', xlabel='Time (h)', ylabel=r'Signal $10^{3}$')
        axes.legend(title='Conditions')
        self.addCleanup(plt.close, self.figure)

    def assert_editable(self, svg):
        root = ET.fromstring(svg)
        texts = root.findall('.//svg:text', NS)
        self.assertTrue(texts)
        labels = [''.join(node.itertext()).strip() for node in texts]
        for label in ['Editable title', 'Time (h)', 'Sample A', 'Conditions']:
            self.assertIn(label, labels)
        # MathText still uses editable text spans for its base and exponent.
        self.assertTrue(root.findall('.//svg:text/svg:tspan', NS))
        self.assertTrue(root.findall('.//svg:path', NS))
        self.assertFalse(root.findall('.//svg:image', NS))
        return root

    def test_shared_svg_export_preserves_text_and_pdf_settings(self):
        with tempfile.TemporaryDirectory() as temp, matplotlib.rc_context({'svg.fonttype': 'path'}):
            baseline = StringIO()
            self.figure.savefig(baseline, format='svg', bbox_inches='tight')
            pdf = Mock()
            pdf.savefig.side_effect = lambda *args, **kwargs: self.assertEqual(matplotlib.rcParams['svg.fonttype'], 'path')
            save_figure_pdf_and_svg(pdf, temp, 'example', 1, export_svg=True)
            svg = next(Path(temp).rglob('*.svg')).read_text()
            root = self.assert_editable(svg)
            self.assertLess(len(list(root.iter())), len(list(ET.fromstring(baseline.getvalue()).iter())))
            def geometry(svg_root):
                for parent in svg_root.iter():
                    for child in list(parent):
                        if child.get('id', '').startswith('text_'):
                            parent.remove(child)
                return [(p.get('d'), p.get('style')) for p in svg_root.findall('.//svg:path', NS)]
            self.assertEqual(geometry(root), geometry(ET.fromstring(baseline.getvalue())))
            pdf.savefig.assert_called_once()
            self.assertEqual(matplotlib.rcParams['svg.fonttype'], 'path')

    def test_recipe_svg_export_preserves_text_and_restores_global_setting(self):
        recipe = recipe_from_matplotlib(self.figure, plot_key='01_editable')
        with matplotlib.rc_context({'svg.fonttype': 'path'}):
            svg, normalized, renderer = render_plot_recipe_svg(recipe)
            self.assert_editable(svg)
            self.assertEqual(matplotlib.rcParams['svg.fonttype'], 'path')
            self.assertEqual(renderer['name'], 'plot_recipe_adapter')


if __name__ == '__main__': unittest.main()
