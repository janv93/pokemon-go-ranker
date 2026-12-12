https://janv93.github.io/pokemon-go-ranker/

Installable as an app (PWA).

Pokémon GO rankings with data from LeekDuck, Snack Nap, PvPoke, Pokebattler and the game master:

- **IV**: how your IVs rank in Little, Great, Ultra and Master League.
- **Auto**: pick a Pokémon and see how it ranks among Pokémon of its own type in Rocket, Raid and Max Battles.
- **Rocket**: the fastest Pokémon to farm Team GO Rocket with fast moves only.
- **Raid**: the best attackers against each current raid boss, plus all-time and current rankings for 5★ and mega raids.
- **Max**: the best attackers, tanks and healers against each current Max Battle boss, plus an all-time ranking for 5★ and 6★ bosses.

Built with Claude.

## Raid feed

Raid bosses are scraped from [LeekDuck](https://leekduck.com/raid-bosses/) by
`.github/workflows/scrape-data.yml` and published to `data/raids.json`. The app
checks every 10 minutes while visible and on resume. If this feed is unavailable,
invalid, the app retains the last cached LeekDuck bosses and marks them as
potentially outdated.
The feed includes current and near-future raid events; the app selects regular
and shadow lineups using their start and end times in the device's timezone.

The same workflow publishes the current Power Spot roster from
[Snack Nap](https://www.snacknap.com/max-battles) and scheduled featured Max
events from [LeekDuck](https://leekduck.com/feeds/events.json) to `data/max.json`.
The feed is refreshed every 15 minutes; the app combines the live roster with
LeekDuck event start/end times. Pokebattler remains the source for historical
boss stats. On refresh failure, the app keeps its cached roster and warns that it
may be stale; it does not fall back to Pokebattler's current-boss flags.

The same workflow also publishes Rocket lineups from
[LeekDuck](https://leekduck.com/rocket-lineups/) to `data/rocket.json`. The app
checks the feed every 10 minutes while visible and on resume. If it is unavailable
or invalid, the app retains the previous lineups and warns that they may be stale.
Each scrape can publish independently if another fails; the workflow reports
failure if any scrape fails. Feeds are committed only when their data changes;
their timestamps indicate the last change, not the last successful scrape. The
app cannot detect a failed scrape while an otherwise valid published feed remains
available, so monitor workflow failures separately.

The workflow has no GitHub cron schedule. Run **Scrape data** manually in
Actions, or configure an external timer to send a POST every 10 minutes:

```text
https://api.github.com/repos/janv93/pokemon-go-ranker/actions/workflows/scrape-data.yml/dispatches
```

Headers: `Accept: application/vnd.github+json`,
`Content-Type: application/json`, `Authorization: Bearer YOUR_TOKEN`.
Body: `{"ref":"main"}`.

Use a fine-grained token restricted to this repository with **Actions: Read and
write** permission. Keep the token private, never in this repository or a URL.
A successful dispatch returns HTTP 204; check the Actions run separately to
confirm scraping and publication succeeded. GitHub Pages hosts the app; the
raid feed uses GitHub's raw endpoint so workflow commits do not require a Pages
rebuild.

The scraper fails without overwriting the feed if fetching or parsing fails.
To check it locally:

```sh
python -m pip install -r scripts/requirements.txt
python -m unittest discover -s scripts -p 'test_*.py'
node scripts/test_raid_feed.js
node scripts/test_rocket_feed.js
node scripts/test_max_feed.js
python scripts/scrape_raids.py
python scripts/scrape_rocket.py
python scripts/scrape_max.py
```
