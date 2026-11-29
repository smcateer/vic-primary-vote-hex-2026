# Victorian state election 2026 — hex maps

This is a personal, apolitical data visualisation project. My interest is in how we represent election results geographically, not in advocating for any political party or outcome.

In a conventional electoral map, large rural electorates dominate the visualisation while small metropolitan electorates can be almost invisible. Here, each of Victoria's 88 Legislative Assembly districts is represented by a single equal-sized hexagon, irrespective of its geographical area.

The project revisits my [2020 hex-mapping experiment](https://gist.github.com/smcateer/d810f397f39b4153f0a555d0363b488c), using a hexagonal approximation of the state's outline and a minimum-cost assignment of electoral districts to tiles. The assignment minimises the sum of the eighth powers of centroid distances. Port Phillip Bay is filled in the cartogram outline to avoid a distracting hole.

Much of the implementation was **vibe coded** with ChatGPT. The code and results should be treated accordingly: inspect the implementation, check the source data, and don't assume that the visualisations are independently assured.

[View the published maps](https://smcateer.github.io/vic-primary-vote-hex-2026/).

## What is mapped

Five maps show first-preference vote shares for the Coalition (Liberal and National), Labor, Greens, One Nation, and Other (all remaining candidates, including independents). All maps use the same tile positions and a shared 0–60% scale with matched CIELAB lightness. Shares above 60% retain their numeric labels but use the maximum colour. The website orders the maps by statewide first-preference share (total votes for each grouping divided by total formal votes across all 88 districts), not the unweighted average of district percentages. The order and statewide percentages update automatically; image URLs remain fixed.

## Data and updates

The automated results refresh retrieves candidate first-preference counts from the [Victorian Electoral Commission](https://www.vec.vic.gov.au/results/2026-results/district-election-page). Vote shares use formal votes as the denominator. The initial snapshot was transcribed from The Nightly's 29 November 2026 results; its exact retrieval time was not recorded. The first successful VEC refresh replaces that snapshot. Results are provisional until declared, and the 88 district pages may have different update times. Map timestamps indicate the data retrieval time in Melbourne, not the time each vote was counted. The initial snapshot has a date only.

## GitHub Actions

There are two manual refresh workflows and one automatic publishing workflow. Run the refreshes from the repository's [Actions tab](https://github.com/smcateer/vic-primary-vote-hex-2026/actions) using **Run workflow** on the main branch.

| Workflow | Trigger | What it does |
| --- | --- | --- |
| [Refresh results](https://github.com/smcateer/vic-primary-vote-hex-2026/actions/workflows/refresh-results.yml) | Manual or daily at 20:17 UTC (06:17 AEST / 07:17 AEDT the following day) | Fetches all 88 VEC district pages, validates counts, saves a historical snapshot, renders five maps using the existing geometry, and updates the website order. The initial installation also used a one-time bootstrap trigger. |
| [Refresh map](https://github.com/smcateer/vic-primary-vote-hex-2026/actions/workflows/refresh-map.yml) | Manual only | Downloads the original boundary ZIP (verified against its recorded SHA-256 checksum), regenerates the hex layout and re-renders maps from the saved results, without fetching votes. |
| [Deploy Pages](https://github.com/smcateer/vic-primary-vote-hex-2026/actions/workflows/deploy-pages.yml) | Automatically after successful refreshes or a push to website source files | Recalculates the statewide ranking from the saved counts and publishes the website, maps and latest data through GitHub Pages. |

Both refreshes run the unit tests before generating outputs, and share a concurrency group to avoid conflicting commits. The results scraper checks district coverage, candidate counts, vote shares and formal vote totals. If scraping, validation or rendering fails, the new results and maps are not committed, so previously published outputs remain available. GitHub schedules are best-effort; they may run late or stop after repository inactivity.

GitHub Pages must be configured to use GitHub Actions (Settings → Pages). Stable image URLs use the base `https://smcateer.github.io/vic-primary-vote-hex-2026/maps/` and filenames `coalition.png`, `labor.png`, `greens.png`, `one_nation.png`, `other.png` (SVG equivalents also available).

## Files

- `src/` — layout generation, VEC extraction, rendering and validation.
- `data/` — Fixed layout, latest vote shares, retrieval metadata and historical snapshots.
- `maps/` — PNG and SVG outputs at stable paths (`coalition`, `labor`, `greens`, `one_nation`, `other`).
- `tests/` — parser and statewide-ranking tests.

## Reproducing locally

Use Python 3.12 and install the pinned dependencies:

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests
python src/fetch_results.py       # optional: retrieve current official results
python src/render_maps.py         # use saved geometry and results
python src/build_site.py          # update website ordering from official counts
python src/generate_hex_layout.py # optional: rebuild the layout, then render again
```

## Attribution and limitations

Boundary data: [Electoral Boundaries Commission, 2021 redivision](https://ebc.vic.gov.au/Past-Redivisions/Default.html). The original boundary ZIP is downloaded on demand and is not committed to the repository. The cartogram is an abstraction rather than a geographically faithful map. The official results should be consulted for electoral information. This project is not affiliated with the VEC or any political party.
