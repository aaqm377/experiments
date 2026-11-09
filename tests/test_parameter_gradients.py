"""Parameter gradients reflect numeric values and retain legacy behavior."""
import unittest

from functions.main_hub.plot_gradients import apply_condition_colors, normalize_gradient


class ParameterGradientTests(unittest.TestCase):
    def setUp(self):
        values = [("negative", 999, 999), ("experimental", 10, 100),
                  ("experimental", 0, 50), ("experimental", 5, 0),
                  ("experimental", 5, 50), ("experimental", None, "bad")]
        self.recipe = {"conditions": [{"id": str(i), "legend_metadata": {
            "control": role, "parameter_1_value": p1, "parameter_2_value": p2}}
            for i, (role, p1, p2) in enumerate(values)],
            "series": [{"mark": "line", "condition_id": str(i), "style": {"color": "#abcdef"}}
                       for i in range(len(values))], "axes": {"legend": {"items": []}}}

    def colors(self, parameter, **kwargs):
        gradient = normalize_gradient({"enabled": True, "low": "#000000", "high": "#ffffff",
                                       "parameter": parameter, "negative": "#123456"})
        recipe = apply_condition_colors(self.recipe, gradient, kwargs)
        return [item["style"]["color"] for item in recipe["series"]]

    def test_parameter_values_determine_color_independent_of_order(self):
        self.assertEqual(self.colors("parameter_1")[:5], ["#123456", "#ffffff", "#000000", "#808080", "#808080"])
        self.assertEqual(self.colors("parameter_2")[:5], ["#123456", "#ffffff", "#808080", "#000000", "#808080"])
        self.assertEqual(self.colors("parameter_1")[5], "#8c564b")
        self.assertEqual(self.colors("parameter_1", **{"3": "#ff00ff"})[3], "#ff00ff")

    def test_single_value_uses_low_and_old_payloads_use_condition_order(self):
        for item in self.recipe["conditions"][1:5]:
            item["legend_metadata"]["parameter_1_value"] = 5
        self.assertEqual(self.colors("parameter_1")[1:5], ["#000000"] * 4)
        old = normalize_gradient({"enabled": True, "low": "#000000", "high": "#ffffff"})
        self.assertEqual(old["parameter"], "order")
        colors = [s["style"]["color"] for s in apply_condition_colors(self.recipe, old)["series"]]
        self.assertEqual((colors[1], colors[5]), ("#000000", "#ffffff"))
        with self.assertRaises(ValueError):
            normalize_gradient({"parameter": "bad"})
