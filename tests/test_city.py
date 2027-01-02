import unittest
import xml.etree.ElementTree as ET

import city


SVG_NS = {"svg": "http://www.w3.org/2000/svg"}


class ContributionCityHoverTests(unittest.TestCase):
    def test_every_day_has_native_face_tooltips_and_custom_label(self):
        weeks = [[
            (1, 4, "2026-12-28"),
            (2, 0, "2026-12-29"),
        ]]
        root = ET.fromstring(city.render(weeks))
        day_groups = [
            node for node in root.findall(".//svg:g", SVG_NS)
            if "day" in node.attrib.get("class", "").split()
        ]

        self.assertEqual(len(day_groups), 2)

        for day in day_groups:
            self.assertEqual(day.attrib.get("pointer-events"), "all")
            self.assertIsNotNone(day.find("svg:title", SVG_NS))

            tooltip_group = day.find("svg:g[@class='tip']", SVG_NS)
            self.assertIsNotNone(tooltip_group)
            self.assertIsNotNone(tooltip_group.find("svg:text", SVG_NS))

            face_titles = day.findall(".//svg:polygon/svg:title", SVG_NS)
            self.assertGreaterEqual(len(face_titles), 1)

        style = root.find("svg:style", SVG_NS).text
        self.assertIn(".day:hover > .tip", style)
        self.assertIn(".day:focus > .tip", style)

    def test_native_tooltip_includes_day_and_exact_count(self):
        weeks = [[(1, 4, "2026-12-28")]]
        root = ET.fromstring(city.render(weeks))
        titles = [
            node.text
            for node in root.findall(".//svg:g[@class='b day']//svg:title", SVG_NS)
        ]
        self.assertTrue(any("Monday, December 28, 2026: 4 contributions" in title for title in titles))


if __name__ == "__main__":
    unittest.main()
