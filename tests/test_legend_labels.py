"""Legend identity capture and field catalogs follow their producing legends."""

import unittest

import matplotlib.pyplot as plt
import pandas as pd

from functions.plotting.legend_labels import (
    LEGEND_IDENTITY_FIELDS, PARAMETER_RESPONSE_LEGEND_FIELDS,
    format_legend_identity, legend_field_options, legend_metadata,
)
from functions.plotting.plot_recipes import condition_recipe_context, recipe_from_matplotlib, set_plot_recipe_context
from functions.plotting.plotting_functions import build_legend_handles, make_color_key


class LegendLabelTests(unittest.TestCase):
    def test_parameter_name_value_and_unit_form_readable_components(self):
        metadata = {"parameter_2": "440nm blue light", "parameter_2_value": "100", "parameter_2_units": "%"}
        cases = (
            (("parameter_2", "parameter_2_value", "parameter_2_units"), "440nm blue light (100%)"),
            (("parameter_2",), "440nm blue light"),
            (("parameter_2_value", "parameter_2_units"), "100%"),
            (("parameter_2_value",), "100"),
            (("parameter_2_units",), "%"),
            (("parameter_2", "parameter_2_value"), "440nm blue light (100)"),
        )
        for keys, expected in cases:
            with self.subTest(keys=keys):
                self.assertEqual(format_legend_identity(metadata, dict.fromkeys(keys, True)), expected)
        metadata.update(condition_reporter="WT", parameter_1="IPTG", parameter_1_value="5", parameter_1_units="mM")
        self.assertEqual(format_legend_identity(metadata, dict.fromkeys(metadata, True)),
                         "WT | IPTG (5mM) | 440nm blue light (100%)")
        metadata["parameter_2_value"] = ""
        metadata["parameter_2_units"] = ""
        self.assertEqual(format_legend_identity(metadata, {"parameter_2": True, "parameter_2_value": True}), "440nm blue light")

    def tearDown(self):
        plt.close("all")

    def test_shared_legend_captures_raw_identity_parts_and_links(self):
        row = {"condition": "WT", "reporter": "GFP", "condition_reporter": "WT (GFP)",
               "parameter_1": "IPTG", "parameter_1_value": 5.0, "parameter_1_units": "mM",
               "parameter_2": "light", "parameter_2_value": 10.0, "parameter_2_units": "min",
               "control": "experimental", "unique_label": "condition-a"}
        frame = pd.DataFrame([row])
        figure, axes = plt.subplots()
        build_legend_handles(axes, frame, {"color_mapping": {"gradient_by": "parameter_1"}},
                             {make_color_key(row): "#336699"})
        set_plot_recipe_context(figure, condition_recipe_context(frame, plot_family="lum"))
        recipe = recipe_from_matplotlib(figure, plot_key="01_example")
        self.assertEqual(legend_field_options(recipe), LEGEND_IDENTITY_FIELDS)
        metadata = recipe["conditions"][0]["legend_metadata"]
        from functions.plotting.lum_graph import _recipe_conditions
        self.assertEqual(_recipe_conditions(frame)[0]["legend_metadata"], metadata)
        self.assertEqual(metadata["parameter_1"], "IPTG")
        self.assertEqual(metadata["parameter_1_value"], "5")
        self.assertEqual(metadata["parameter_1_units"], "mM")
        self.assertEqual(metadata["control"], "experimental")
        self.assertEqual(recipe["axes"]["legend"]["items"][0]["condition_ids"], ["condition-a"])
        self.assertEqual(format_legend_identity(metadata, {"parameter_1_value": True, "control": True}),
                         "5 | experimental")

    def test_missing_components_are_blank_and_recorded_catalog_wins(self):
        metadata = legend_metadata({"parameter_1_value": float("nan"), "control": "negative"})
        self.assertEqual(metadata["parameter_1_value"], "")
        self.assertEqual(format_legend_identity(metadata, {"control": True}), "negative")
        recipe = {"producer": {"module": "MIC_graph"},
                  "axes": {"legend": {"identity_fields": list(LEGEND_IDENTITY_FIELDS)}}}
        self.assertEqual(legend_field_options(recipe), LEGEND_IDENTITY_FIELDS)
        self.assertEqual(legend_field_options({"producer": {"module": "MIC_graph"}}), PARAMETER_RESPONSE_LEGEND_FIELDS)
