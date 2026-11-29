"""Update website map order using statewide formal first-preference counts."""
import csv
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
PARTIES = {
    "coalition": "Coalition",
    "labor": "Labor",
    "greens": "Greens",
    "one_nation": "One Nation",
    "other": "Other",
}

def statewide_order(rows):
    rows = list(rows)
    if len(rows) != 88 or len({r["district"] for r in rows}) != 88:
        raise ValueError("Expected 88 unique districts")
    totals = dict.fromkeys(PARTIES, 0)
    formal = 0
    for row in rows:
        n = int(row["formal_votes"])
        counts = {p: int(row[p + "_votes"]) for p in PARTIES}
        if n <= 0 or any(v < 0 for v in counts.values()) or sum(counts.values()) != n:
            raise ValueError("Invalid formal vote counts: " + row["district"])
        formal += n
        for p, v in counts.items():
            totals[p] += v
    return [(p, 100 * totals[p] / formal) for p in sorted(totals, key=lambda p: (-totals[p], p))]

def main():
    with (ROOT / "data/latest_results.csv").open(encoding="utf-8", newline="") as f:
        order = statewide_order(csv.DictReader(f))
    sections = "\n".join(
        f'<section><h2>{PARTIES[p]} <span class="share">{share:.2f}%</span></h2>'
        f'<img src="maps/{p}.png" alt="{PARTIES[p]} primary vote by district"></section>'
        for p, share in order
    )
    path = ROOT / "index.html"
    old = path.read_text(encoding="utf-8")
    new, count = re.subn(
        r"<!-- MAPS_START -->.*?<!-- MAPS_END -->",
        lambda _: "<!-- MAPS_START -->\n" + sections + "\n<!-- MAPS_END -->",
        old,
        flags=re.S,
    )
    if count != 1:
        raise ValueError("Expected exactly one map section")
    path.write_text(new, encoding="utf-8")

if __name__ == "__main__":
    main()
