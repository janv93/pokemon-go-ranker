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
    snacknap = BeautifulSoup(fetch("https://www.snacknap.com/max-battles"), "html.parser")
    snack_content = snacknap.select_one("main") or snacknap
    print(
        "SNACKNAP PAGE",
        snacknap.title.get_text(" ", strip=True) if snacknap.title else "",
        [h.get_text(" ", strip=True) for h in snack_content.select("h1, h2, h3")],
        snack_content.get_text(" ", strip=True)[:5000],
    )
    match = snacknap.find(string=re.compile(r"D-Max Chansey", re.I))
    if match:
        node = match.parent
        for _ in range(7):
            print("SNACKNAP CARD", node.name, node.get("class"), str(node)[:1600])
            node = node.parent
    for heading in snack_content.find_all(re.compile(r"^h[1-6]$")):
        if "tier" in heading.get_text(" ", strip=True).lower():
            print("SNACKNAP TIER", heading.get_text(" ", strip=True), str(heading.parent)[:1600])
    feed_events = json.loads(fetch(URL))
    for event in feed_events:
        start = parse_event_date(event["start"])
        end = parse_event_date(event["end"])
        if start > now + timedelta(days=14) or end < now - timedelta(days=14):
            continue
        html = fetch(f"{BASE_URL}/events/{event['eventID']}/")
        content = BeautifulSoup(html, "html.parser").select_one(".page-content")
        if content:
            text = content.get_text(" ", strip=True)
            if re.search(r"\b(?:Chansey|Deino|Espurr)\b", text, re.I):
                print(f"ROSTER CANDIDATE {event['eventID']}: {text[:2500]}")
    events = collect_events(feed_events, now, fetch)
    output = Path(__file__).resolve().parents[1] / "data" / "max.json"
    write_feed(output, {
        "events": events,
        "source": URL,
    }, now.isoformat())
    for event in events:
        print(f"{event['start']} to {event['end']}: {event['b']}")


if __name__ == "__main__":
    main()
