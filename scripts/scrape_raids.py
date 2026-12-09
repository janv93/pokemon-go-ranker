import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup


URL = "https://leekduck.com/raid-bosses/"
TIERS = {
    "1": "1-Star Raids",
    "2": "2-Star Raids",
    "3": "3-Star Raids",
    "4": "4-Star Raids",
    "5": "5-Star Raids",
    "6": "6-Star Raids",
    "mega": "Mega Raids",
}


def parse_raids(html):
    soup = BeautifulSoup(html, "html.parser")
    bosses = []
    seen = set()
    for grid in soup.select("div.grid"):
        cards = grid.select("div.card")
        if not cards:
            continue
        header = grid.find_previous_sibling("h2", class_="header")
        if header is None:
            raise ValueError("Raid grid has no tier heading")
        tier = header.get_text(" ", strip=True) or TIERS.get(
            str(header.get("data-tier", "")).lower(), ""
        )
        if not tier or not (
            tier in TIERS.values()
            or tier.lower().startswith(("mega", "super mega", "primal", "ultra"))
        ):
            raise ValueError(f"Unrecognized raid tier: {tier!r}")
        for card in cards:
            name_element = card.select_one("p.name, .identity .name")
            name = name_element.get_text(" ", strip=True) if name_element else ""
            if not name:
                raise ValueError("Raid card has no Pokemon name")
            key = (name, tier)
            if key not in seen:
                seen.add(key)
                bosses.append(list(key))
    if not bosses:
        raise ValueError("No raid bosses found; refusing to replace the feed")
    return bosses


def main():
    request = Request(URL, headers={"User-Agent": "pokemon-go-ranker raid updater"})
    with urlopen(request, timeout=30) as response:
        bosses = parse_raids(response.read().decode("utf-8"))
    output = Path(__file__).resolve().parents[1] / "data" / "raids.json"
    output.parent.mkdir(exist_ok=True)
    payload = {
        "b": bosses,
        "updatedAt": datetime.now(timezone.utc).isoformat(),
        "source": URL,
    }
    output.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n")
    print(f"Scraped {len(bosses)} bosses from {URL}")
    for name, tier in bosses:
        print(f"  {tier}: {name}")


if __name__ == "__main__":
    main()
