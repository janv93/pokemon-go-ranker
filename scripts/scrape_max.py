import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from feed import write_feed


BASE_URL = "https://leekduck.com"
URL = BASE_URL + "/feeds/events.json"
MAX_EVENT = re.compile(r"(?:max|dynamax|gigantamax|gmax)", re.IGNORECASE)
TIERS = {
    "one": "1",
    "two": "2",
    "three": "3",
    "four": "4",
    "five": "5",
    "six": "6",
}


def parse_tier(text, gigantamax):
    match = re.search(r"\b(one|two|three|four|five|six|[1-6])[\s-]*star\b", text, re.I)
    if match:
        value = match.group(1).lower()
        return TIERS.get(value, value)
    return "6" if gigantamax else "1"


def parse_max_battles(html):
    soup = BeautifulSoup(html, "html.parser")
    content = soup.select_one(".page-content")
    if content is None:
        raise ValueError("LeekDuck event has no page content")

    title = " ".join(x.get_text(" ", strip=True) for x in content.select("h1"))
    title_is_gmax = bool(re.search(r"gigantamax|g-max", title, re.I))
    if re.search(r"\bmax\s+mondays?\b", title, re.I):
        bosses = []
        seen = set()
        tier = parse_tier(title, title_is_gmax)
        for name_element in content.select(".pkmn-list-flex .pkmn-name"):
            name = name_element.get_text(" ", strip=True)
            gigantamax = bool(re.search(r"gigantamax|g-max", name + " " + title, re.I))
            name = re.sub(r"^(?:gigantamax|dynamax|g-max)\s+", "", name, flags=re.I).strip()
            if not name:
                raise ValueError("Max Battle card has no Pokémon name")
            key = (name.casefold(), gigantamax, tier)
            if key not in seen:
                seen.add(key)
                bosses.append({"name": name, "gigantamax": gigantamax, "tier": tier})
        return bosses

    section = None
    max_battles = False
    heading = title
    bosses = []
    seen = set()

    for element in content.select("h2, h3, h4, .pkmn-list-flex"):
        if element.name == "h2":
            element_id = element.get("id", "")
            top_level = "event-section-header" in element.get("class", [])
            text = element.get_text(" ", strip=True)
            if element_id == "raids":
                section = "raids"
                max_battles = False
            elif element_id.endswith("max-battles") or "max battle" in text.lower():
                section = "max"
                max_battles = True
                heading = text
            elif top_level:
                section = None
                max_battles = False
            elif section:
                heading = text
                max_battles = bool(re.search(r"max battles?|gigantamax|g-max", text, re.I))
            continue

        if element.name in {"h3", "h4"}:
            heading = element.get_text(" ", strip=True)
            if re.search(r"max battles?|gigantamax|g-max|dynamax", heading, re.I):
                max_battles = True
                if section is None:
                    section = "raids"
            elif section == "max" or section == "raids":
                max_battles = False
            continue

        if not max_battles:
            continue
        tier = parse_tier(heading, bool(re.search(r"gigantamax|g-max", heading, re.I) or title_is_gmax))
        for card in element.select(".pkmn-list-item"):
            name_element = card.select_one(".pkmn-name")
            name = name_element.get_text(" ", strip=True) if name_element else ""
            if not name:
                raise ValueError("Max Battle card has no Pokémon name")
            gigantamax = bool(
                re.search(r"gigantamax|g-max", name + " " + heading, re.I)
                or title_is_gmax
            )
            name = re.sub(r"^(?:gigantamax|dynamax|g-max)\s+", "", name, flags=re.I).strip()
            if not name:
                raise ValueError("Max Battle card has no Pokémon name")
            key = (name.casefold(), gigantamax, tier)
            if key not in seen:
                seen.add(key)
                bosses.append({"name": name, "gigantamax": gigantamax, "tier": tier})

    return bosses


def parse_event_date(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Missing LeekDuck event date")
    date = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return date.replace(tzinfo=timezone.utc) if date.tzinfo is None else date


def collect_events(events, now, get):
    if not isinstance(events, list):
        raise ValueError("Invalid LeekDuck event feed")

    result = []
    candidate_ids = []
    eligible_ids = []
    for event in events:
        if not isinstance(event, dict):
            raise ValueError("Invalid LeekDuck event")
        event_id = event.get("eventID")
        if not isinstance(event_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", event_id):
            raise ValueError(f"Invalid LeekDuck event ID: {event_id!r}")
        start = parse_event_date(event.get("start"))
        end = parse_event_date(event.get("end"))
        if start >= end:
            raise ValueError("Invalid LeekDuck event interval")
        is_current = start <= now < end
        if not is_current and (
            not MAX_EVENT.search(event_id)
            or start > now + timedelta(days=30)
            or end < now - timedelta(days=1)
        ):
            continue

        candidate_ids.append(event_id)
        eligible_ids.append(event_id)
        html = get(f"{BASE_URL}/events/{event_id}/")
        bosses = parse_max_battles(html)
        if is_current and not bosses:
            page = BeautifulSoup(html, "html.parser")
            content = page.select_one(".page-content")
            if content:
                print(
                    f"No Max Battle section in current event {event_id}: "
                    f"{[h.get_text(' ', strip=True) for h in content.select('h1, h2, h3, h4')]}"
                )
        if bosses:
            result.append({
                "start": event["start"],
                "end": event["end"],
                "b": bosses,
            })

    if not result:
        raise ValueError(
            "No current or near-future Max Battle bosses found "
            f"(matching event IDs: {candidate_ids[:20]!r}; "
            f"within date window: {eligible_ids[:20]!r})"
        )
    return result


def fetch(url):
    request = Request(url, headers={"User-Agent": "pokemon-go-ranker Max Battle updater"})
    with urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8")


def main():
    now = datetime.now(timezone.utc)
    for path in (
        "/boss/", "/bosses/", "/raid-bosses/", "/max/", "/max-battle/",
        "/power-spots/", "/feeds/bosses.json", "/feeds/boss.json",
        "/feeds/raids.json", "/feeds/max.json", "/feeds/max-battles.json",
        "/feeds/dynamax.json", "/sitemap.xml",
    ):
        try:
            html = fetch(BASE_URL + path)
            soup = BeautifulSoup(html, "html.parser")
            locations = [x.get_text(strip=True) for x in soup.select("loc")]
            links = sorted({
                link.get("href", "")
                for link in soup.select("a[href]")
                if re.search(r"max|dynamax|power.?spot|boss", link.get("href", ""), re.I)
            })
            headings = [h.get_text(" ", strip=True) for h in soup.select("h1, h2, h3")][:30]
            print(f"PROBE {path}: title={soup.title.get_text(' ', strip=True) if soup.title else ''!r}; headings={headings!r}; links={links[:30]!r}; locations={[x for x in locations if re.search('max|dynamax|power|boss', x, re.I)][:30]!r}")
        except Exception as error:
            print(f"PROBE {path}: {error}")
    events = collect_events(json.loads(fetch(URL)), now, fetch)
    output = Path(__file__).resolve().parents[1] / "data" / "max.json"
    write_feed(output, {
        "events": events,
        "source": URL,
    }, now.isoformat())
    for event in events:
        print(f"{event['start']} to {event['end']}: {event['b']}")


if __name__ == "__main__":
    main()
