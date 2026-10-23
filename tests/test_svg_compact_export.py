"""Compact SVG retains editable presentation and bakes only scientific marks."""
from io import StringIO, BytesIO
import base64
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

from functions.plotting.svg_export import render_editable_svg, simplify_svg_groups, SVG_DATA_DPI

NS = {'svg': 'http://www.w3.org/2000/svg'}
XLINK = '{http://www.w3.org/1999/xlink}href'


class CompactSvgTests(unittest.TestCase):
    def setUp(self):
        self.fig, self.ax = plt.subplots(figsize=(5, 3))
        self.addCleanup(plt.close, self.fig)

    def test_data_marks_and_value_annotations_are_rasterized_but_presentation_is_editable(self):
        ax = self.ax
        ax.bar([0, 1], [2, 3], color=['red', 'blue'], alpha=.6)
        ax.scatter([.1, .9], [2.1, 2.9], label='Observations')
        line, = ax.plot([0, 1], [2, 3], label='Model')
        ax.errorbar([0, 1], [2, 3], yerr=[.2, .3], capsize=3)
        ax.fill_between([0, 1], [1.8, 2.8], [2.2, 3.2], alpha=.15)
        ax.axvspan(.3, .6, alpha=.1)
        value = ax.text(0, 2.2, '2.00')
        ax.set(title='Editable title', xlabel='Elapsed time', ylabel='Response')
        ax.grid(True)
        ax.legend(title='Editable legend')
        original = [(a, a.get_rasterized()) for a in (*ax.lines, *ax.collections, *ax.patches, *ax.texts)]
        coordinates = line.get_xydata().copy()
        svg = render_editable_svg(self.fig, bbox_inches='tight')
        root = ET.fromstring(svg)
        labels = [''.join(n.itertext()).strip() for n in root.findall('.//svg:text', NS)]
        for label in ['Editable title', 'Elapsed time', 'Response', 'Editable legend', 'Observations', 'Model']:
            self.assertIn(label, labels)
        self.assertNotIn('2.00', labels)
        self.assertEqual([(a, a.get_rasterized()) for a, _ in original], original)
        np.testing.assert_array_equal(line.get_xydata(), coordinates)
        self.assertFalse(value.get_rasterized())
        images = root.findall('.//svg:image', NS)
        self.assertTrue(images)
        for image in images:
            self.assertTrue(image.get(XLINK).startswith('data:image/png;base64,'))
        self.assertIsNotNone(root.find('.//svg:g[@id="legend_1"]', NS))
        self.assertTrue(root.findall('.//svg:path', NS))  # axes/grid/legend stay vector

    def test_dense_scatter_is_one_data_image_instead_of_thousands_of_markers(self):
        x = np.linspace(0, 1, 2000)
        self.ax.scatter(x, np.sin(x * 20), s=4)
        root = ET.fromstring(render_editable_svg(self.fig))
        self.assertEqual(len(root.findall('.//svg:image', NS)), 1)
        self.assertLess(len(list(root.iter())), 200)
        self.assertEqual(len(self.ax.collections[0].get_offsets()), 2000)

    def test_cleanup_preserves_styles_clipping_transforms_custom_and_referenced_groups(self):
        source = '''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink">
        <defs><clipPath id="clip"><rect width="5" height="5"/></clipPath></defs>
        <style>#text_7 { fill: red; }</style>
        <g id="axes_1"><g id="line2d_1"><path d="M0 0L1 1"/></g>
        <g id="text_1" transform="translate(2,3)"><text>A</text></g>
        <g clip-path="url(#clip)"><g><path d="M1 1L2 2"/></g></g>
        <g id="patch_2" opacity=".4"><path d="M2 2L3 3"/></g>
        <g id="scientific-layer"><path d="M3 3L4 4"/></g>
        <g id="line2d_9"><path d="M4 4L5 5"/></g><use xlink:href="#line2d_9"/>
        <g id="text_7"><text>Referenced by CSS</text></g></g></svg>'''
        root = ET.fromstring(simplify_svg_groups(source))
        groups = {n.get('id'): n for n in root.findall('.//svg:g', NS) if n.get('id')}
        self.assertNotIn('line2d_1', groups)
        for name in ['axes_1','text_1','patch_2','scientific-layer','line2d_9','text_7']:
            self.assertIn(name, groups)
        self.assertEqual(groups['text_1'].get('transform'), 'translate(2,3)')
        self.assertIsNotNone(root.find('.//svg:g[@clip-path="url(#clip)"]', NS))
        self.assertEqual([n.get('d') for n in root.findall('.//svg:path', NS)],
                         ['M0 0L1 1','M1 1L2 2','M2 2L3 3','M3 3L4 4','M4 4L5 5'])

    def test_group_cleanup_preserves_all_non_group_nodes_exactly(self):
        # Only wrapper nodes change; every painted/definition node stays intact.
        self.ax.plot([0, 1], [1, 2])
        raw = StringIO()
        with matplotlib.rc_context({'svg.fonttype': 'none'}):
            self.fig.savefig(raw, format='svg')
        root = ET.fromstring(raw.getvalue())
        compact = ET.fromstring(simplify_svg_groups(raw.getvalue()))
        def leaves(tree):
            return [(n.tag, dict(n.attrib), n.text) for n in tree.iter() if n.tag != '{http://www.w3.org/2000/svg}g']
        self.assertEqual(leaves(root), leaves(compact))
        self.assertLess(len(list(compact.iter())), len(list(root.iter())))

    def test_original_raster_flags_and_rc_settings_are_restored_on_failure(self):
        line, = self.ax.plot([0, 1], [0, 1])
        self.ax.scatter([0], [0], rasterized=True)
        with matplotlib.rc_context({'svg.fonttype':'path', 'svg.image_inline':False}):
            with patch.object(self.fig, 'savefig', side_effect=RuntimeError('failed render')):
                with self.assertRaisesRegex(RuntimeError,'failed render'):
                    render_editable_svg(self.fig)
            self.assertFalse(line.get_rasterized())
            self.assertTrue(self.ax.collections[0].get_rasterized())
            self.assertEqual(matplotlib.rcParams['svg.fonttype'],'path')
            self.assertFalse(matplotlib.rcParams['svg.image_inline'])

    def test_inset_axes_data_is_also_baked_and_resolution_is_300_dpi(self):
        inset = self.ax.inset_axes([.2,.2,.5,.5])
        inset.plot([0,1],[1,0])
        svg = render_editable_svg(self.fig)
        images = ET.fromstring(svg).findall('.//svg:image',NS)
        self.assertTrue(images)
        image = images[0]
        png = Image.open(BytesIO(base64.b64decode(image.get(XLINK).split(',',1)[1])))
        width_points = float(image.get('width'))
        self.assertAlmostEqual(png.width / (width_points / 72), SVG_DATA_DPI, delta=2)
        self.assertFalse(inset.lines[0].get_rasterized())


if __name__ == '__main__': unittest.main()
