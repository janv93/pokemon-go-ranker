import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from feed import write_feed


CURRENT_URL = "https://www.snacknap.com/max-battles"


def parse_current_bosses(html):
    soup = BeautifulSoup(html, "html.parser")
    cards = soup.select(".to-card[data-tier]")
    bosses = []
    seen = set()

    for card in cards:
        tier_match = re.fullmatch(r"t([1-6])", card.get("data-tier", ""))
        if not tier_match:
            raise ValueError(f"Invalid Snack Nap Max Battle tier: {card.get('data-tier')!r}")
        for label in card.select(".pkmn-title"):
            text = label.get_text(" ", strip=True)
            match = re.fullmatch(r"(D-Max|Dynamax|G-Max|Gigantamax)\s+(.+)", text, re.I)
            if not match:
                raise ValueError(f"Invalid Snack Nap Max Battle boss: {text!r}")
            gigantamax = match.group(1).lower() in {"g-max", "gigantamax"}
            name = match.group(2).strip()
            tier = "6" if gigantamax else tier_match.group(1)
            key = (name.casefold(), gigantamax, tier)
            if key not in seen:
                seen.add(key)
                bosses.append({
                    "name": name,
                    "gigantamax": gigantamax,
                    "tier": tier,
                })

    if not 8 <= len(bosses) <= 150:
        raise ValueError(f"Unexpected Snack Nap Max Battle roster size: {len(bosses)}")
    return bosses


def fetch(url):
    request = Request(url, headers={"User-Agent": "pokemon-go-ranker Max Battle updater"})
    with urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8")


def main():
    now = datetime.now(timezone.utc)
    current = parse_current_bosses(fetch(CURRENT_URL))
    output = Path(__file__).resolve().parents[1] / "data" / "max.json"
    write_feed(output, {
        "current": current,
        "source": CURRENT_URL,
    }, now.isoformat())
    print(f"Current Power Spot bosses: {len(current)}")


if __name__ == "__main__":
    main()
