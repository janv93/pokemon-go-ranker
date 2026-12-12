import unittest
from datetime import datetime, timezone

from scrape_max import collect_events, parse_current_bosses, parse_max_battles


def page(headings, name="Inteleon", title="Gigantamax Inteleon Max Battle Day"):
    return f"""
    <div class="page-content">
      <h1>{title}</h1>
      {headings}
      <div class="pkmn-list-flex">
        <div class="pkmn-list-item"><span class="pkmn-name">{name}</span></div>
      </div>
    </div>
    """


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
        html = '<div id="to-cards">' + "".join(
            f'<div class="to-card" data-tier="{tier}"><div class="snk-tile">'
            f'<p class="pkmn-title">{name}</p></div></div>'
            for tier, name in labels
        ) + "</div>"

        bosses = parse_current_bosses(html)

        self.assertEqual(len(bosses), 8)
        self.assertIn({"name": "Chansey", "gigantamax": False, "tier": "3"}, bosses)
        self.assertIn({"name": "Deino", "gigantamax": False, "tier": "3"}, bosses)
        self.assertIn({"name": "Espurr", "gigantamax": False, "tier": "2"}, bosses)
        self.assertIn({"name": "Charizard", "gigantamax": True, "tier": "6"}, bosses)

    def test_rejects_unexpected_live_roster_shapes(self):
        with self.assertRaisesRegex(ValueError, "roster size"):
            parse_current_bosses('<div class="to-card" data-tier="t3"></div>')
        html = '<div class="to-card" data-tier="t7"><p class="pkmn-title">D-Max Eevee</p></div>'
        with self.assertRaisesRegex(ValueError, "tier"):
            parse_current_bosses(html)

    def test_extracts_only_max_battles_and_detects_gigantamax(self):
        html = """
        <div class="page-content">
          <h1>Max Battle Day</h1>
          <h2 id="raids" class="event-section-header">Raids</h2>
          <h3>Five-Star Raids</h3>
          <div class="pkmn-list-flex"><div class="pkmn-list-item"><span class="pkmn-name">Heatran</span></div></div>
          <h3>Gigantamax Battles</h3>
          <div class="pkmn-list-flex"><div class="pkmn-list-item"><span class="pkmn-name">Inteleon</span></div></div>
          <h2 id="features" class="event-section-header">Features</h2>
          <h3>Special Background</h3>
          <div class="pkmn-list-flex"><div class="pkmn-list-item"><span class="pkmn-name">Pikachu</span></div></div>
        </div>
        """
        self.assertEqual(parse_max_battles(html), [
            {"name": "Inteleon", "gigantamax": True, "tier": "6"},
        ])

    def test_detects_dynamax_and_uses_star_tier(self):
        html = page(
            '<h2 id="max-battles" class="event-section-header">Max Battles</h2>'
            '<h3>Three-Star Max Battles</h3>',
            name="Dynamax Inteleon",
            title="Max Battle Day",
        )
        self.assertEqual(parse_max_battles(html), [
            {"name": "Inteleon", "gigantamax": False, "tier": "3"},
        ])

    def test_extracts_featured_dynamax_pokemon_from_max_monday(self):
        html = page(
            '<h2>Leek Duck</h2>',
            name="Eevee",
            title="Dynamax Eevee during Max\u00a0Monday",
        )
        self.assertEqual(parse_max_battles(html), [
            {"name": "Eevee", "gigantamax": False, "tier": "1"},
        ])

    def test_collects_only_active_or_near_future_max_events(self):
        now = datetime(2026, 12, 12, 12, tzinfo=timezone.utc)
        events = [
            {"eventID": "old-max-battle", "start": "2026-11-01T10:00:00Z", "end": "2026-11-02T10:00:00Z"},
            {"eventID": "max-battle-day", "start": "2026-12-10T10:00:00Z", "end": "2026-12-13T10:00:00Z"},
            {"eventID": "ordinary-event", "start": "2026-12-10T10:00:00Z", "end": "2026-12-13T10:00:00Z"},
            {"eventID": "gbl-season_cup-2026", "start": "2026-12-10T10:00:00Z", "end": "2026-12-13T10:00:00Z"},
            {"eventID": "future-max", "start": "2026-12-14T10:00:00Z", "end": "2026-12-14T20:00:00Z"},
        ]
        urls = []

        def get(url):
            urls.append(url)
            return page('<h2 id="max-battles" class="event-section-header">Max Battles</h2>')

        result = collect_events(events, now, get)
        self.assertEqual(len(result), 2)
        self.assertEqual(len(urls), 2)
        self.assertEqual(result[0]["start"], "2026-12-10T10:00:00Z")
        self.assertTrue(all(x["b"][0]["gigantamax"] for x in result))

    def test_rejects_empty_or_invalid_event_pages(self):
        with self.assertRaisesRegex(ValueError, "no page content"):
            parse_max_battles("<html>Blocked</html>")
        with self.assertRaisesRegex(ValueError, "No current"):
            collect_events([
                {"eventID": "max-battle", "start": "2026-12-10T00:00:00Z", "end": "2026-12-13T00:00:00Z"}
            ], datetime(2026, 12, 12, tzinfo=timezone.utc), lambda _: "<div class='page-content'></div>")


if __name__ == "__main__":
    unittest.main()
