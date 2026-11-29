# Victorian state election 2026 — hex maps

This is a personal, apolitical data visualisation project. My interest is in how we represent election results geographically, not in advocating for any political party or outcome.

In a conventional electoral map, large rural electorates dominate the visualisation while small metropolitan electorates can be almost invisible. Here, each of Victoria's 88 Legislative Assembly districts is represented by a single equal-sized hexagon, irrespective of its geographical area.

The project revisits my [2020 hex-mapping experiment](https://gist.github.com/smcateer/d810f397f39b4153f0a555d0363b488c), using a hexagonal approximation of the state's outline and a minimum-cost assignment of electoral districts to tiles. The assignment minimises the sum of the eighth powers of centroid distances. Port Phillip Bay is filled in the cartogram outline to avoid a distracting hole.

Much of the implementation was **vibe coded** with ChatGPT. The code and results should be treated accordingly: inspect the implementation, check the source data, and don't assume that the visualisations are independently assured.

## What is mapped

Five maps show first-preference vote shares for the Coalition (Liberal and National), Labor, Greens, One Nation, and Other (all remaining candidates, including independents). All maps use the same tile positions and a shared 0–60% scale with matched CIELAB lightness. Shares above 60% retain their numeric labels but use the maximum colour.

## Data and updates

The automated results refresh retrieves candidate first-preference counts from the [Victorian Electoral Commission](https://www.vec.vic.gov.au/results/2026-results/district-election-page). Vote shares use formal votes as the denominator. The initial snapshot was transcribed from The Nightly's 29 November 2026 results; its exact retrieval time was not recorded. The first successful VEC refresh replaces that snapshot. Results are provisional until declared, and the 88 district pages may have different update times. Map timestamps indicate the data retrieval time in Melbourne, not the time each vote was counted. The initial snapshot has a date only.

Two workflows are available in GitHub Actions:

- **Refresh results:** manual or daily (20:17 UTC). Fetches and validates the results, saves a timestamped CSV snapshot, and re-renders the five maps using the existing hex geometry.
- **Refresh map:** manual only. Rebuilds the tile geometry from the boundary data and re-renders the maps using the most recently saved results, without fetching new votes.

If fetching, validation or rendering fails, the workflow does not commit the new data or images. Previous published outputs remain available. The Pages deployment runs after successful refreshes. GitHub schedules are best-effort; they may run late or stop after repository inactivity.

## Files

- `src/` — layout generation, VEC extraction, rendering and validation.
- `data/` — EBC 2021 redivision boundaries, fixed layout, latest vote shares, retrieval metadata and historical snapshots.
- `maps/` — PNG and SVG outputs at stable paths (`coalition`, `labor`, `greens`, `one_nation`, `other`).
- `tests/` — parser tests using synthetic HTML fixtures.

## Reproducing locally

Use Python 3.12 and install the pinned dependencies:

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests
python src/fetch_results.py       # optional: retrieve current official results
python src/render_maps.py         # use saved geometry and results
python src/generate_hex_layout.py # optional: rebuild the layout, then render again
```

## Attribution and limitations

Boundary data: [Electoral Boundaries Commission, 2021 redivision](https://ebc.vic.gov.au/Past-Redivisions/Default.html). The cartogram is an abstraction rather than a geographically faithful map. The official results should be consulted for electoral information. This project is not affiliated with the VEC or any political party.
