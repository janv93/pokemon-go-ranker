import unittest

from scrape_raids import parse_raids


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


if __name__ == "__main__":
    unittest.main()
