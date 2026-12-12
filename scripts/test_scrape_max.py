import unittest
from datetime import datetime, timezone

from scrape_max import collect_events, parse_max_battles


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
            if url.endswith(("/ordinary-event/", "/gbl-season_cup-2026/")):
                return "<div class='page-content'><h1>Ordinary Event</h1></div>"
            return page('<h2 id="max-battles" class="event-section-header">Max Battles</h2>')

        result = collect_events(events, now, get)
        self.assertEqual(len(result), 2)
        self.assertEqual(len(urls), 4)
        self.assertEqual(result[0]["start"], "2026-12-10T10:00:00Z")
        self.assertTrue(all(x["b"][0]["gigantamax"] for x in result))

    def test_collects_max_battles_from_current_season_event(self):
        now = datetime(2026, 12, 12, 12, tzinfo=timezone.utc)
        event = {
            "eventID": "daydream-destinations",
            "start": "2026-12-01T10:00:00Z",
            "end": "2027-01-05T10:00:00Z",
        }
        html = page(
            '<h2 id="max-battles" class="event-section-header">Max Battles</h2>'
            '<h3>Three-Star Max Battles</h3>',
            name="Chansey",
            title="Daydream Destinations",
        )

        result = collect_events([event], now, lambda _: html)

        self.assertEqual(result[0]["b"], [
            {"name": "Chansey", "gigantamax": False, "tier": "3"},
        ])

    def test_rejects_empty_or_invalid_event_pages(self):
        with self.assertRaisesRegex(ValueError, "no page content"):
            parse_max_battles("<html>Blocked</html>")
        with self.assertRaisesRegex(ValueError, "No current"):
            collect_events([
                {"eventID": "max-battle", "start": "2026-12-10T00:00:00Z", "end": "2026-12-13T00:00:00Z"}
            ], datetime(2026, 12, 12, tzinfo=timezone.utc), lambda _: "<div class='page-content'></div>")


if __name__ == "__main__":
    unittest.main()
