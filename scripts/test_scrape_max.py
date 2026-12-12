import unittest

from scrape_max import parse_current_bosses


def roster(labels):
    cards = "".join(
        f'<div class="to-card" data-tier="{tier}"><div class="snk-tile">'
        f'<p class="pkmn-title">{name}</p></div></div>'
        for tier, name in labels
    )
    return f'<div id="to-cards">{cards}</div>'


class MaxBattleScraperTests(unittest.TestCase):
    def test_extracts_live_bosses_and_tiers_from_current_roster(self):
        labels = [
            ("t3", "D-Max Chansey"),
            ("t3", "D-Max Deino"),
            ("t2", "D-Max Espurr"),
            ("t1", "D-Max Eevee"),
            ("t1", "D-Max Pikachu"),
            ("t2", "D-Max Shuckle"),
            ("t3", "D-Max Falinks"),
            ("t6", "G-Max Charizard"),
        ]

        bosses = parse_current_bosses(roster(labels))

        self.assertEqual(len(bosses), 8)
        self.assertIn({"name": "Chansey", "gigantamax": False, "tier": "3"}, bosses)
        self.assertIn({"name": "Deino", "gigantamax": False, "tier": "3"}, bosses)
        self.assertIn({"name": "Espurr", "gigantamax": False, "tier": "2"}, bosses)
        self.assertIn({"name": "Charizard", "gigantamax": True, "tier": "6"}, bosses)

    def test_rejects_unexpected_live_roster_shapes(self):
        with self.assertRaisesRegex(ValueError, "roster size"):
            parse_current_bosses(roster([("t3", "D-Max Chansey")]))
        with self.assertRaisesRegex(ValueError, "tier"):
            parse_current_bosses(roster([("t7", "D-Max Chansey")]))
        with self.assertRaisesRegex(ValueError, "boss"):
            parse_current_bosses(roster([("t3", "Chansey")]))


if __name__ == "__main__":
    unittest.main()
