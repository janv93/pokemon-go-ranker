import unittest
from datetime import datetime, timezone

from scrape_raids import collect_events, parse_raids


class RaidScraperTests(unittest.TestCase):
    def test_tiers_names_and_duplicates(self):
        html = """
        <h2 class="header">3-Star Raids</h2>
        <div class="grid">
          <div class="card"><p class="name">Rillaboom</p></div>
          <div class="card"><p class="name">Rillaboom</p></div>
        </div>
        <h2 class="header" data-tier="5"></h2>
        <div class="grid">
          <div class="card"><div class="identity"><span class="name">Heatran</span></div></div>
        </div>
        <h2 class="header">Mega Raids</h2>
        <div class="grid"><div class="card"><p class="name">Mega Slowbro</p></div></div>
        """
        self.assertEqual(
            parse_raids(html),
            [["Rillaboom", "3-Star Raids"], ["Heatran", "5-Star Raids"],
             ["Mega Slowbro", "Mega Raids"]],
        )

    def test_invalid_pages_fail_instead_of_publishing(self):
        for html in [
            "<html>Access denied</html>",
            '<div class="grid"><div class="card"><p class="name">Heatran</p></div></div>',
            '<h2 class="header">New tier</h2><div class="grid"><div class="card"></div></div>',
            '<h2 class="header">5-Star Raids</h2><div class="grid"><div class="card"></div></div>',
        ]:
            with self.subTest(html=html), self.assertRaises(ValueError):
                parse_raids(html)

    def test_manifest_event_windows_and_timezone(self):
        def event(slug, start, end, local=True, tags=None):
            return {"slug": slug, "start_date": start, "end_date": end,
                    "local_time": local, "tags": tags or []}
        now = datetime(2026, 12, 9, 10, tzinfo=timezone.utc)
        manifest = {
            "regular_raids": [
                event("old", "2026-12-08 10:00:00 -0800", "2026-12-09 06:00:00 -0800", tags=["Event"]),
                event("new", "2026-12-09 06:00:00 -0800", "2026-12-14 20:00:00 -0800", tags=["Event"]),
                event("later", "2026-12-20 06:00:00 -0800", "2026-12-21 06:00:00 -0800"),
                event("exclusive", "2026-12-09 09:00:00 -0800", "2026-12-09 12:00:00 -0800", tags=["Exclusive"]),
            ],
            "shadow_raids": [event("shadow", "2026-12-08 00:00:00 +0000", "2026-12-10 00:00:00 +0000", False)],
        }
        urls = []
        def get(url):
            urls.append(url)
            return '<h2 class="header">5-Star Raids</h2><div class="grid"><div class="card"><p class="name">Heatran</p></div></div>'
        result = collect_events(manifest, now, get)
        self.assertEqual(len(result["regular"]), 2)
        self.assertEqual(result["regular"][1]["start"], "2026-12-09T06:00:00")
        self.assertEqual(result["shadow"][0]["start"], "2026-12-08T00:00:00+00:00")
        self.assertEqual(result["regular"][1]["b"], [["Heatran", "5-Star Raids"]])
        self.assertEqual(len(urls), 3)


if __name__ == "__main__":
    unittest.main()
