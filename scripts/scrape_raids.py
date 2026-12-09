import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup


BASE_URL = "https://leekduck.com"
URL = BASE_URL + "/raids/manifest.json"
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


def fetch(url):
    request = Request(url, headers={"User-Agent": "pokemon-go-ranker raid updater"})
    with urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8")


def parse_date(value, local_time):
    date = datetime.strptime(value, "%Y-%m-%d %H:%M:%S %z")
    return date.replace(tzinfo=None) if local_time else date


def collect_events(manifest, now, get=fetch):
    result = {}
    for kind in ("regular", "shadow"):
        entries = manifest[f"{kind}_raids"]
        if not isinstance(entries, list):
            raise ValueError(f"Invalid {kind} raid list")
        result[kind] = []
        for event in entries:
            tags = event["tags"]
            if not isinstance(tags, list):
                raise ValueError("Invalid raid tags")
            if "Exclusive" in tags:
                continue
            local = event["local_time"]
            if not isinstance(local, bool):
                raise ValueError("Invalid raid timezone")
            start = parse_date(event["start_date"], local)
            end = parse_date(event["end_date"], local)
            if start >= end:
                raise ValueError("Invalid raid event interval")
            current = now.replace(tzinfo=None) if local else now
            if start > current + timedelta(hours=36) or end < current - timedelta(hours=36):
                continue
            slug = event["slug"]
            if not re.fullmatch(r"[a-z0-9-]+", slug):
                raise ValueError("Invalid raid slug")
            bosses = parse_raids(get(f"{BASE_URL}/raids/{slug}.html"))
            result[kind].append({
                "start": start.isoformat(),
                "end": end.isoformat(),
                "event": "Event" in tags,
                "b": bosses,
            })
        if not result[kind]:
            raise ValueError(f"No {kind} raid events in the current window")
    return result


def main():
    now = datetime.now(timezone.utc)
    events = collect_events(json.loads(fetch(URL)), now)
    output = Path(__file__).resolve().parents[1] / "data" / "raids.json"
    output.parent.mkdir(exist_ok=True)
    payload = {
        "events": events,
        "updatedAt": now.isoformat(),
        "source": URL,
    }
    output.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n")
    for kind, entries in events.items():
        for entry in entries:
            print(f"{kind}: {entry['start']} to {entry['end']}: {entry['b']}")


if __name__ == "__main__":
    main()
