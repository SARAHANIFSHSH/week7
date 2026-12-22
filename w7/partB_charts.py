"""Week 7, Task B: four static charts from clean/.   Run after partA_process.py"""
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in [HERE, *HERE.parents] if (p / "dashlib.py").exists())
sys.path.insert(0, str(ROOT))
import geolib, vizlib
from vizlib import PALETTE

CLEAN = HERE / "clean"
MODES = ["Metro", "Bus", "BRT", "Ferry"]
MODE_COLOURS = {"Metro": "#0072B2", "Bus": "#D55E00", "BRT": "#009E73", "Ferry": "#16202E"}
MARKS = dict(zip(MODES, ["o", "s", "^", "D"]))
STYLES = dict(zip(MODES, ["-", "--", "-.", ":"]))
SOURCE = "Source: synthetic course data, CDB601220 Week 7. "


def finish(fig, name, caption):
    fig.text(0.01, -0.045, caption, fontsize=8.5, va="top", ha="left", color=PALETTE["ink"])
    lines = caption.count("\n") + 1
    note = SOURCE + "Cleaning rules: partA_decisions.md."
    fig.text(0.01, -0.055 - lines * 0.17 / fig.get_size_inches()[1], note, fontsize=7,
             va="top", color=PALETTE["ink_soft"])
    fig.savefig(HERE / name, dpi=300, bbox_inches="tight", facecolor=PALETTE["surface"])
    plt.close(fig)


def title(fig, main, sub):
    fig.subplots_adjust(top=0.98)
    fig.text(0.01, 1.06, main, fontsize=13, fontweight="bold", va="bottom")
    fig.text(0.01, 1.015, sub, fontsize=9, va="bottom", color=PALETTE["ink_soft"])


def daily_wide():
    y = pd.read_csv(CLEAN / "ridership_daily.csv", parse_dates=["date"])
    w = y.pivot(index="date", columns="mode", values="boardings")
    return w.reindex(pd.date_range(y.date.min(), y.date.max()))


def chart_trend():
    w = daily_wide()
    fig, ax = plt.subplots(figsize=(11, 5.2))
    for m in MODES:
        ax.plot(w.index, w[m] / 1e6, color=MODE_COLOURS[m], lw=1.1, ls=STYLES[m])
        last = w[m].dropna()
        ax.annotate(f"{m}", (w.index[-1], last.iloc[-1] / 1e6), xytext=(8, 0), textcoords="offset points",
                    color=MODE_COLOURS[m], fontsize=9.5, fontweight="bold", va="center")
    ax.axvspan(pd.Timestamp("2026-02-09"), pd.Timestamp("2026-02-22"), color=PALETTE["grid"])
    ax.text(pd.Timestamp("2026-02-15"), 0.2, "Metro:\n14 days\nnot filed", ha="center", fontsize=8)
    ax.axvspan(pd.Timestamp("2026-09-22"), w.index[-1], color=PALETTE["muted"], alpha=0.35)
    ax.text(pd.Timestamp("2026-09-20"), 1.57, "22-30 Sep: Bus and Ferry did not file", ha="right", fontsize=8)
    ax.set_ylim(0, 1.65)
    ax.set_xlim(w.index[0], w.index[-1])
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=3))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax.set_ylabel("boardings per day (millions)")
    a = w.loc["2026-08"].mean()
    title(fig, f"Metro now carries {a.Metro / a.Bus:.1f} times as many boardings a day as bus",
          "Daily boardings (not journeys) by mode, 1 Apr 2025 to 30 Sep 2026. Daily values, no smoothing; "
          "breaks in a line are days nobody filed.")
    finish(fig, "partB_1.png", "Decision it supports: where to put drivers and vehicles first. Metro demand grew "
           "and bus demand fell; the ratio in the title is August 2026, the last complete month.")


def chart_shares():
    f = pd.read_csv(CLEAN / "fare_revenue.csv")
    months = ["2025-04", "2026-08"]
    rows = [(f"{col[1]}\n{pd.Period(m).strftime('%b %Y')}", f[f.month == m].groupby("mode")[col[0]].sum())
            for col in [("trips", "Journeys"), ("revenue_pkr", "Revenue")] for m in months]
    fig, ax = plt.subplots(figsize=(11, 4.4))
    hatch = dict(zip(MODES, ["", "//", "..", ""]))
    for i, (label, s) in enumerate(rows):
        share, left = s / s.sum() * 100, 0.0
        for m in ["Metro", "BRT", "Bus", "Ferry"]:
            ax.barh(i, share[m], left=left, color=MODE_COLOURS[m], hatch=hatch[m], edgecolor="white", height=0.66)
            if share[m] > 6:
                ax.text(left + share[m] / 2, i, f"{m} {share[m]:.1f}%", ha="center", va="center", color="white",
                        fontsize=9, fontweight="bold", bbox=dict(fc=MODE_COLOURS[m], ec="none", pad=1.5))
            else:
                ax.text(101, i, f"{m} {share[m]:.1f}%", va="center", fontsize=8.5)
            left += share[m]
        total = f"{s.sum() / 1e6:,.1f}m journeys" if i < 2 else f"PKR {s.sum() / 1e6:,.0f}m"
        ax.text(113, i, total, va="center", fontsize=8.5, color=PALETTE["ink_soft"])
    ax.set_yticks(range(4), [r[0] for r in rows])
    ax.invert_yaxis()
    ax.set_xlim(0, 130)
    ax.set_xticks(range(0, 101, 25))
    ax.set_xlabel("share of that month's total (%)")
    ax.grid(False)
    title(fig, "Metro went from about a quarter of journeys to about half",
          "Part-to-whole of the fare table (journeys, not boardings), April 2025 vs August 2026. Totals on the right: "
          "journeys +12.1%, revenue +26.9%.")
    finish(fig, "partB_2.png", "Decision it supports: which mode's capacity to plan for. Quote the JOURNEY bars for "
           "demand. Revenue shares are shown too because a metro journey\nearns more than a bus journey, so the same "
           "month looks different in money. Ticket-type rows are summed; 'All tickets' rows removed.")


def chart_map():
    d = pd.read_csv(CLEAN / "district_transit.csv")
    feats = geolib.read_geojson(CLEAN / "regions.geojson")
    d["rate"] = d.boardings_annual / d.population * 1000
    fig, ax = plt.subplots(figsize=(8, 9))
    edges = geolib.choropleth(ax, feats, dict(zip(d.code, d.rate)), "natural", 5, edgecolor=PALETTE["ink_soft"],
                              legend_title="annual boardings\nper 1,000 residents\n(Jenks, 5 classes)")
    lat_ts = np.mean([p[1] for f in feats for p in f["ring"]])
    top = d.nlargest(3, "rate")
    for rank, row in enumerate(top.itertuples(), 1):
        px, py = geolib.equal_area_xy(row.lon, row.lat, lat_ts=lat_ts)
        ax.text(px, py, f"{rank}. {row.code}\n{row.district}\n{row.rate:,.0f}", ha="center", va="center",
                fontsize=8, fontweight="bold", bbox=dict(fc="white", ec="none", alpha=0.9, pad=2))
    print("map class breaks:", [round(e) for e in edges])
    title(fig, f"{top.district.iloc[0]} and {top.district.iloc[1]} use transit most for their size",
          "Boardings in the 12 months to 31 Aug 2026 per 1,000 residents of each district, all 24 districts.")
    pooled = d.boardings_annual.sum() / d.population.sum() * 1000
    finish(fig, "partB_3.png", "Decision it supports: which districts to study first for the next corridor.\n"
           f"Breaks: {', '.join(f'{e:,.0f}' for e in edges)}. National: {pooled:,.0f}.\n"
           "Equal-area projection. High use per resident is not proof of unmet need.")


def chart_scatter():
    r = pd.read_csv(CLEAN / "routes.csv")
    s = r.dropna(subset=["punctuality_pct", "crowding_index"])
    fig, axs = plt.subplots(1, 5, figsize=(15, 3.8), sharex=True, sharey=True, gridspec_kw=dict(wspace=0.22))
    for ax, m in zip(axs, ["All routes", *MODES]):
        g = s if m == "All routes" else s[s["mode"] == m]
        for mm in MODES:
            h = g[g["mode"] == mm]
            ax.scatter(h.crowding_index, h.punctuality_pct, color=MODE_COLOURS[mm], marker=MARKS[mm], s=30,
                       edgecolor="white", lw=0.5)
        b, a = np.polyfit(g.crowding_index, g.punctuality_pct, 1)
        x = np.array([g.crowding_index.min(), g.crowding_index.max()])
        ax.plot(x, a + b * x, color=PALETTE["muted"], lw=1.4)
        ax.set_title(f"{m} (n={len(g)}, r={g.crowding_index.corr(g.punctuality_pct):+.2f})", fontsize=10)
        ax.set_xlabel("crowding index")
    axs[0].set_ylabel("departures on time (%)")
    title(fig, "The network-wide link between crowding and punctuality does not hold inside any mode",
          "One point per route. x = peak passengers / capacity; y = share of departures on time. "
          "Grey line = straight-line fit. Shared axes; y does not start at zero.")
    fig.subplots_adjust(top=0.90)
    finish(fig, "partB_4.png", "Decision it supports: do not use the network-wide link to argue that crowding is "
           f"harmless. {len(r) - len(s)} of {len(r)} routes left out (punctuality filed as a code).\nMetro and ferry have "
           "only 3 points each and BRT 6, so their slopes are a hint to check, not a proven effect. Bus shows almost no link.")


if __name__ == "__main__":
    vizlib.style_defaults()
    for fn in (chart_trend, chart_shares, chart_map, chart_scatter):
        fn()
    print("wrote partB_1.png .. partB_4.png")
