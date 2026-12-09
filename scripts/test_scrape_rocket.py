import unittest

from scrape_rocket import parse_lineups


def profile(name, title, pokemon="Pikachu", type_name=""):
    image = f'<div class="type"><img src="/types/{type_name}.png"></div>' if type_name else ""
    slots = "".join(f'<div class="slot"><div class="shadow-pokemon" data-pokemon="{pokemon}"></div></div>' for _ in range(3))
    return f'<div class="rocket-profile"><div class="name">{name}</div><div class="title">{title}</div>{image}{slots}</div>'


class RocketScraperTests(unittest.TestCase):
    def test_lineups_keep_types_slots_and_multipliers(self):
        html = profile("Fire-type Female Grunt", "Team GO Rocket Grunt", "Charmander", "fire")
        html += profile("Cliff", "Team GO Rocket Leader", "Cubone")
        html += profile("Giovanni", "Team GO Rocket Boss", "Persian")
        self.assertEqual(parse_lineups(html), [
            ["Fire-type Female Grunt", "fire", [["Charmander"], ["Charmander"], ["Charmander"]], 1],
            ["Cliff", "", [["Cubone"], ["Cubone"], ["Cubone"]], 1.05],
            ["Giovanni", "", [["Persian"], ["Persian"], ["Persian"]], 1.15],
        ])

    def test_incomplete_pages_are_rejected(self):
        valid = profile("Grunt", "Grunt") + profile("Leader", "Leader") + profile("Boss", "Boss")
        for html in ["", profile("Grunt", "Grunt"), valid.replace('data-pokemon="Pikachu"', 'data-pokemon=""', 1),
                     valid.replace('<div class="slot">', '<div class="other">', 1)]:
            with self.subTest(html=html), self.assertRaises(ValueError):
                parse_lineups(html)


if __name__ == "__main__":
    unittest.main()
