"""Week 7, Task D: the one screen. Run after partA_process.py."""
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in [HERE, *HERE.parents] if (p / "dashlib.py").exists())
sys.path.insert(0, str(ROOT))
import dashlib, geolib, vizlib
from vizlib import PALETTE

UP, DOWN, GREY, INK = "#0072B2", "#D55E00", "#9AA7B4", "#16202E"
BOARD_PALETTE = [UP, DOWN, GREY, INK]
CHANNEL_PLAN = [
    {"panel": "verdict", "hue": "direction of change", "shape": "direction of change"},
    {"panel": "by_mode", "x": "change in on-time points", "y": "mode", "hue": "direction of change"},
    {"panel": "mix", "x": "quarter", "y": "share of departures"},
    {"panel": "map", "lightness": "boardings per 1,000 residents"},
    {"panel": "money", "x": "cause", "y": "revenue PKR", "hue": "direction of change"},
]
Q1, Q2 = ("2025-04-01", "2025-06-30"), ("2026-04-01", "2026-06-30")


def numbers():
    y = pd.read_csv(HERE / "clean" / "ridership_daily.csv", parse_dates=["date"]).dropna(subset=["trips_on_time"])
    punct = dashlib.rate_decomposition(y[y.date.between(*Q1)], y[y.date.between(*Q2)],
                                       "mode", "trips_on_time", "trips_operated")
    f = pd.read_csv(HERE / "clean" / "fare_revenue.csv")
    f["product"] = f["mode"] + " " + f.ticket_type
    a, b = f[f.month == "2025-04"], f[f.month == "2026-08"]
    fare = dashlib.rate_decomposition(a, b, "product", "revenue_pkr", "trips", per=1.0)
    money = {"start": a.revenue_pkr.sum(), "end": b.revenue_pkr.sum(),
             "volume": (b.trips.sum() - a.trips.sum()) * fare["rate_before"],
             "mix": b.trips.sum() * fare["mix"], "price": b.trips.sum() * fare["within"]}
    assert abs(money["start"] + money["volume"] + money["mix"] + money["price"] - money["end"]) < 1
    return punct, fare, money, (b.trips.sum() / a.trips.sum() - 1) * 100


def head(ax, question, answer):
    ax.set_title("")
    ax.text(0, 1.17, question, transform=ax.transAxes, fontsize=8.5, color=PALETTE["ink_soft"])
    ax.text(0, 1.05, answer, transform=ax.transAxes, fontsize=10.5, fontweight="bold")


def main():
    vizlib.style_defaults()
    punct, fare, money, journeys = numbers()
    g = punct["groups"]
    assert punct["reversal"]
    fig = plt.figure(figsize=(16, 10))
    ax = dashlib.dashboard_grid(
        fig, [["verdict", "by_mode", "mix"], ["map", "money", "money"]],
        headline="Punctuality got worse in every mode. The published rise comes from running fewer buses",
        standfirst="Punctuality = departures on time / departures run, Apr-Jun 2025 vs Apr-Jun 2026.  District use = "
                   "boardings per 1,000 residents, 12 months to 31 Aug 2026.\nMoney = journeys (not boardings) and PKR, "
                   "April 2025 vs August 2026.",
        hspace=0.62, wspace=0.42, top=0.82, height_ratios=[1, 1.12], width_ratios=[1.25, 1, 1])
    fig.subplots_adjust(left=0.04, right=0.97, bottom=0.11)

    # 1. the verdict: true number first, published number beside it
    a = ax["verdict"]
    a.set_axis_off()
    a.text(0, 1.17, "1. IS SERVICE GETTING BETTER?", transform=a.transAxes, fontsize=8.5, color=PALETTE["ink_soft"])
    a.text(0, 1.02, "No. With the same mix of services:", transform=a.transAxes, fontsize=13, fontweight="bold")
    a.text(0, 0.68, f"\u25bc {punct['within']:.2f}", transform=a.transAxes, fontsize=44, fontweight="bold", color=DOWN)
    a.text(0, 0.56, "points on-time, network, like for like", transform=a.transAxes, fontsize=10)
    a.text(0, 0.36, f"Published figure: \u25b2 {punct['change']:+.2f} points\n"
                    f"({punct['rate_before']:.2f}% to {punct['rate_after']:.2f}%)", transform=a.transAxes,
           fontsize=11, color=UP, va="top", fontweight="bold")
    a.text(0, 0.11, f"The change in which services ran added {punct['mix']:+.2f}.\n"
                    f"That hides the {punct['within']:.2f} fall (figures are rounded).", transform=a.transAxes,
           fontsize=9.5, va="top")

    # 2. by mode
    b = ax["by_mode"]
    order = ["Metro", "BRT", "Bus", "Ferry"]
    vals = [g.delta[m] for m in order] + [punct["change"]]
    labels = [f"{m}\n{g.rate_after[m]:.1f}% now" for m in order] + [f"Network\n{punct['rate_after']:.1f}% now"]
    ys = [0, 1, 2, 3, 4.4]
    b.barh(ys, vals, color=[DOWN if v < 0 else UP for v in vals], height=0.65)
    for yy, v in zip(ys, vals):
        b.text(v + (0.08 if v > 0 else -0.08), yy, f"{'\u25b2' if v > 0 else '\u25bc'} {v:+.2f}", va="center",
               ha="left" if v > 0 else "right", fontsize=9, fontweight="bold")
    b.set_yticks(ys, labels, fontsize=8.5)
    b.invert_yaxis()
    b.axvline(0, color=INK, lw=1)
    b.set_xlim(-2.4, 2.7)
    b.set_xlabel("change in on-time, percentage points")
    b.grid(axis="y", visible=False)
    head(b, "2. IS THE HEADLINE REAL?", "All four modes fell; only the total rose")

    # 3. why: the mix
    c = ax["mix"]
    nudge0 = {"Metro": -1.0, "BRT": 1.5, "Bus": 0, "Ferry": 0}
    nudge1 = {"Metro": 3.0, "BRT": -2.5, "Bus": 0, "Ferry": 0}
    for m in order:
        s0, s1 = g.share_before[m], g.share_after[m]
        c.plot([0, 1], [s0, s1], color=INK if m in ("Metro", "Bus") else GREY, marker="o", lw=2)
        c.text(-0.06, s0 + nudge0[m], f"{m} {s0:.1f}%", ha="right", va="center", fontsize=9)
        c.text(1.06, s1 + nudge1[m], f"{s1:.1f}%", ha="left", va="center", fontsize=9)
    c.set_xlim(-0.55, 1.3)
    c.set_ylim(0, 80)
    c.set_xticks([0, 1], ["Apr-Jun 2025", "Apr-Jun 2026"])
    c.set_ylabel("share of departures run (%)")
    c.grid(axis="x", visible=False)
    head(c, "3. WHY DID THE TOTAL RISE?", "Metro, the most punctual, doubled its share")

    # 4. map
    d = pd.read_csv(HERE / "clean" / "district_transit.csv")
    feats = geolib.read_geojson(HERE / "clean" / "regions.geojson")
    d["rate"] = d.boardings_annual / d.population * 1000
    m = ax["map"]
    edges = geolib.choropleth(m, feats, dict(zip(d.code, d.rate)), "natural", 5, cmap="Greys",
                              edgecolor=INK, legend_title="boardings per\n1,000 residents",
                              legend_loc="center left", legend_anchor=(1.0, 0.5))
    m.set_anchor("W")
    lat_ts = np.mean([p[1] for f in feats for p in f["ring"]])
    top = d.nlargest(3, "rate")
    for rank, row in enumerate(top.itertuples(), 1):
        px, py = geolib.equal_area_xy(row.lon, row.lat, lat_ts=lat_ts)
        m.text(px, py, f"{rank}. {row.code}", ha="center", va="center", fontsize=8.5, fontweight="bold",
               bbox=dict(fc="white", ec=INK, lw=0.5, pad=2))
    count = ", ".join(d.nlargest(3, "boardings_annual").code)
    box = m.get_position(original=True)
    x0, y1, y0 = box.x0, box.y1, box.y0
    fig.text(x0, y1 + 0.060, "4. WHERE TO STUDY THE NEXT CORRIDOR?", fontsize=8.5, color=PALETTE["ink_soft"])
    fig.text(x0, y1 + 0.022, "Most use per resident: " + ", ".join(r.district for r in top.itertuples()),
             fontsize=10.5, fontweight="bold")
    fig.text(x0, y0 - 0.02, f"Raw counts would pick {count} (mostly big populations).\n"
             "Use is not unmet need: check crowding and roads first.", fontsize=8.5, va="top")

    # 5. money
    e = ax["money"]
    steps = [("Revenue\nApr 2025", money["start"]), ("More\njourneys", money["volume"]),
             ("More of them on\ndearer products\n(mostly metro)", money["mix"]),
             ("Price per product\nchanged", money["price"]), ("Revenue\nAug 2026", money["end"])]
    level = 0.0
    for i, (name, v) in enumerate(steps):
        total = i in (0, 4)
        bottom = 0 if total else level
        e.bar(i, v / 1e6, bottom=bottom / 1e6, color=GREY if total else (UP if v >= 0 else DOWN), width=0.62)
        text = f"PKR {v / 1e6:,.0f}m" if total else f"{'\u25b2' if v >= 0 else '\u25bc'} {v / 1e6:+,.0f}m"
        e.text(i, (v if total else level + max(v, 0)) / 1e6 + 30, text, ha="center", fontsize=10, fontweight="bold")
        level = v if i == 0 else (level + v if not total else level)
    e.set_xticks(range(5), [s[0] for s in steps], fontsize=9)
    e.set_ylim(0, 2750)
    e.set_ylabel("revenue in the month, PKR millions")
    e.grid(axis="x", visible=False)
    growth = (money["end"] / money["start"] - 1) * 100
    head(e, "5. IS THE FARE BOX RECOVERING?  (revenue only, this does not show cost recovery)",
         f"Revenue {growth:+.1f}%: journeys {journeys:+.1f}% plus a shift to dearer trips. Fares barely moved")
    e.text(0.0, 0.97, f"Average fare PKR {fare['rate_before']:.2f} to {fare['rate_after']:.2f}: "
           f"{fare['mix']:+.2f} from the product mix, {fare['within']:+.2f} from price.",
           transform=e.transAxes, ha="left", va="top", fontsize=9)

    fig.text(0.01, 0.012, "Source: synthetic course data, CDB601220 Week 7. 7 returns with more departures on time than "
             "run are left out of punctuality; unfiled days are not filled. District breaks (Jenks): "
             + ", ".join(f"{v:,.0f}" for v in edges) + ". Equal-area projection.", fontsize=8, color=PALETTE["ink_soft"])
    fig.savefig(HERE / "partD_screen.png", dpi=300, facecolor="white")
    plt.close(fig)
    print("wrote partD_screen.png")


if __name__ == "__main__":
    main()
