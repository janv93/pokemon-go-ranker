import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup


URL = "https://leekduck.com/rocket-lineups/"


def parse_lineups(html):
    soup = BeautifulSoup(html, "html.parser")
    lineups = []
    kinds = set()
    for profile in soup.select(".rocket-profile"):
        name_tag = profile.select_one(".name")
        title_tag = profile.select_one(".title")
        name = " ".join(name_tag.get_text(" ", strip=True).split()) if name_tag else ""
        title = title_tag.get_text(" ", strip=True) if title_tag else ""
        if not name or not title:
            raise ValueError("Rocket profile missing name or title")
        if re.search("boss", title, re.I):
            multiplier = 1.15
            kinds.add("boss")
        elif re.search("leader", title, re.I):
            multiplier = 1.05
            kinds.add("leader")
        elif re.search("grunt", title, re.I) and re.search("grunt", name, re.I):
            multiplier = 1
            kinds.add("grunt")
        else:
            continue
        image = profile.select_one(".type img")
        image_src = image.get("src", "") if image else ""
        type_name = image_src.rsplit("/", 1)[-1].removesuffix(".png").lower()
        slots = profile.select(".slot")
        if len(slots) != 3:
            raise ValueError(f"{name}: expected three lineup slots")
        pokemon = []
        for slot in slots:
            names = [p.get("data-pokemon", "").strip() for p in slot.select(".shadow-pokemon")]
            if not names or not all(names):
                raise ValueError(f"{name}: empty or invalid lineup slot")
            pokemon.append(names)
        lineups.append([name, type_name, pokemon, multiplier])
    if not {"grunt", "leader", "boss"}.issubset(kinds):
        raise ValueError("Rocket page is missing grunts, leaders or the boss")
    return lineups


def main():
    request = Request(URL, headers={"User-Agent": "pokemon-go-ranker rocket updater"})
    with urlopen(request, timeout=30) as response:
        lineups = parse_lineups(response.read().decode("utf-8"))
    output = Path(__file__).resolve().parents[1] / "data" / "rocket.json"
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps({
        "g": lineups,
        "updatedAt": datetime.now(timezone.utc).isoformat(),
        "source": URL,
    }, ensure_ascii=True, indent=2) + "\n")
    print(f"Scraped {len(lineups)} Rocket lineups from {URL}")


if __name__ == "__main__":
    main()
