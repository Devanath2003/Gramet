"""Regenerate mock Google Ads and social exports for a brand.

Usage: python scripts/generate_mock_analytics.py --brand monsooncoast --start 2026-11-02 --days 56 --seed 42
Writes brands/<brand>/data/google_ads.csv and social.csv (social rows are tied to calendar_history.csv item_ids).
"""
import argparse, csv, random, datetime as dt
from pathlib import Path

KEYWORDS = {
    "monsooncoast": [
        ("Kerala Private Tours - UK", "Luxury tours", "kerala luxury tour", 180, 0.045, 1.60, 0.06),
        ("Kerala Private Tours - UK", "Itineraries", "kerala holiday packages", 420, 0.012, 1.20, 0.010),
        ("Kerala Honeymoon - US", "Honeymoon", "romantic houseboat kerala", 70, 0.060, 1.70, 0.07),
        ("Backwaters & Ayurveda - EU", "Ayurveda", "ayurveda retreat kerala", 140, 0.050, 1.30, 0.06),
    ],
    "hillsideleaf": [
        ("Tea Subscription - UK", "Subscription", "tea subscription uk", 200, 0.040, 0.70, 0.05),
        ("Tea Gifts - US", "Gifts", "tea gift set", 300, 0.035, 0.90, 0.045),
    ],
}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--brand", required=True)
    ap.add_argument("--start", default="2026-11-02")
    ap.add_argument("--days", type=int, default=56)
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    rnd = random.Random(a.seed)
    start = dt.date.fromisoformat(a.start)
    out = Path("brands") / a.brand / "data"
    rows = []
    for i in range(a.days):
        d = start + dt.timedelta(days=i)
        for camp, grp, kw, base, ctr, cpc, cvr in KEYWORDS[a.brand]:
            imp = max(0, int(rnd.gauss(base, base * 0.18)))
            clicks = sum(rnd.random() < ctr for _ in range(imp))
            cost = round(clicks * rnd.uniform(cpc * 0.85, cpc * 1.15), 2)
            conv = sum(rnd.random() < cvr for _ in range(clicks))
            rows.append([d.isoformat(), camp, grp, kw, imp, clicks, cost, conv])
    with (out / "google_ads.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "campaign", "ad_group", "keyword", "impressions", "clicks", "cost", "conversions"])
        w.writerows(rows)
    hist = out / "calendar_history.csv"
    if hist.exists():
        srows = []
        for r in csv.DictReader(hist.open()):
            if r["platform"] == "blog":
                continue
            imp = rnd.randint(800, 4000)
            eng = int(imp * rnd.uniform(0.01, 0.06))
            srows.append([r["date"], r["platform"], "P" + r["item_id"][-5:], r["item_id"], imp, int(imp * 0.8),
                          int(eng * 0.72), int(eng * 0.08), int(eng * 0.08), eng - int(eng * 0.88), int(imp * 0.008)])
        with (out / "social.csv").open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["date", "platform", "post_id", "utm_content", "impressions", "reach", "likes", "comments", "shares", "saves", "link_clicks"])
            w.writerows(srows)
    print(f"Wrote mock analytics for {a.brand}")

if __name__ == "__main__":
    main()
