"""Week 7, Task A: raw files -> audit -> clean/.   Run first: python partA_process.py"""
import contextlib, io, json, shutil, sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in [HERE, *HERE.parents] if (p / "data" / "routes.csv").exists() and (p / "dashlib.py").exists())
sys.path.insert(0, str(ROOT))
import dashlib, geolib, vizlib
from partD_screen import CHANNEL_PLAN, BOARD_PALETTE
from partB_charts import MODE_COLOURS

RAW, CLEAN = ROOT / "data", HERE / "clean"
CLEAN.mkdir(exist_ok=True)
log = io.StringIO()
decisions = []


def say(*a):
    print(*a)
    print(*a, file=log)


def decide(file, what, detected, rule, rows):
    decisions.append((file, what, detected, rule, rows))


def audit(name, df, key):
    say(f"\n{'=' * 70}\n{name}: {len(df):,} rows\n{'=' * 70}")
    say("dtypes:\n" + df.dtypes.to_string())
    say(f"key {key} unique: {not df.duplicated(key).any()}  (repeated keys: {int(df.duplicated(key).sum())})")
    say(f"fully duplicated rows: {int(df.duplicated().sum())}")
    say("numeric ranges:\n" + df.describe().T[["min", "max"]].to_string())


# ------------------------------------------------------------ district register
d = pd.read_csv(RAW / "district_transit.csv")
feats = geolib.read_geojson(RAW / "regions.geojson")
codes = {f["code"] for f in feats}
audit("district_transit.csv (as filed)", d, ["code"])
say(f"join to GeoJSON on code, as filed: {d.code.isin(codes).sum()} of {len(codes)} matched; "
    f"unmatched register rows: {d.loc[~d.code.isin(codes), 'code'].tolist()}")

fixed = d.code.str.replace(" ", "", regex=False).str.upper()
n = int((fixed != d.code).sum())
decide("register", "District code typed wrong (d13, 'D 20')", "join to GeoJSON matched only 22 of 24",
       "remove spaces and use capital letters; the district name confirms each one", n)
d["code"] = fixed

extra = ~d.code.isin(codes)
pop_with = int(d.population.sum())
x = d[extra].iloc[0]
inside = [f["code"] for f in feats if geolib._point_in_ring(x.lon, x.lat, f["ring"])]
decide("register", f"Extra row {x.code} {x.district} dropped",
       f"no polygon for this code; its point lies inside {inside[0]}",
       f"not one of the 24 districts, so it is not in any total (population would be {pop_with:,})", int(extra.sum()))
d = d[~extra].copy()

small = d.boardings_annual / d.population < 1
decide("register", "boardings_annual filed in thousands: " + ", ".join(d.code[small]),
       "under 1 boarding per resident per year; all other districts are above 4",
       "multiply by 1,000 (value is then precise to the nearest thousand)", int(small.sum()))
d.loc[small, "boardings_annual"] *= 1000

frac = d.fare_concession_pct < 1
decide("register", "fare_concession_pct filed as a fraction: " + ", ".join(d.code[frac]),
       "values below 1 in a percent column", "multiply by 100", int(frac.sum()))
d.loc[frac, "fare_concession_pct"] = (d.loc[frac, "fare_concession_pct"] * 100).round(1)

bad = d.road_km < 0
decide("register", "road_km = -1 (" + ", ".join(d.code[bad]) + ")", "negative length",
       "it is a code, set to missing (not zero); row kept", int(bad.sum()))
d.loc[bad, "road_km"] = np.nan

# ------------------------------------------------------------------ route table
r = pd.read_csv(RAW / "routes.csv")
audit("routes.csv (as filed)", r, ["route_id"])
say("mode labels as filed:\n" + r["mode"].value_counts().to_string())
labels = {"brt": "BRT", "Bus Rapid Transit": "BRT"}
n = int(r["mode"].isin(labels).sum())
decide("routes", "Same mode typed three ways (BRT, brt, Bus Rapid Transit)", "value_counts() shows 6 labels for 4 modes",
       "map all to BRT", n)
r["mode"] = r["mode"].replace(labels)
bad = r.punctuality_pct > 100
decide("routes", "punctuality_pct = 999", "a percentage above 100", "code, set to missing; row kept", int(bad.sum()))
r.loc[bad, "punctuality_pct"] = np.nan
bad = r.cost_recovery_pct == 0
decide("routes", "cost_recovery_pct = 0.0", "these routes carry millions of boardings, so zero fare money is not possible",
       "code, set to missing; row kept", int(bad.sum()))
r.loc[bad, "cost_recovery_pct"] = np.nan
served = r.districts_served.str.split(";").explode()
say(f"district codes in routes with no register row: {sorted(set(served) - set(d.code))}")

# ---------------------------------------------------------------- daily returns
y = pd.read_csv(RAW / "ridership_daily.csv")
audit("ridership_daily.csv (as filed)", y, ["date", "mode"])
iso = y.date.str.match(r"^\d{4}-\d\d-\d\d$")
dates = pd.to_datetime(y.date.where(iso), format="%Y-%m-%d")
dates = dates.fillna(pd.to_datetime(y.date.where(~iso), format="%d/%m/%Y"))
parts = y.date[~iso].str.split("/", expand=True).astype(int)
fail = int((parts[0] > 12).sum())
other = int(((parts[0] <= 12) & (parts[0] != parts[1])).sum())
same = int(((parts[0] <= 12) & (parts[0] == parts[1])).sum())
say(f"dates not YYYY-MM-DD: {int((~iso).sum())}. A month-first parse fails on {fail} and accepts "
    f"{other + same}: {other} become a different day, {same} have day = month and stay the same")
decide("daily", "Two date formats in one column (YYYY-MM-DD and DD/MM/YYYY)",
       f"pattern match; {fail} of them have a first part above 12",
       "parse each format explicitly, day first for the slash dates", int((~iso).sum()))
y["date"] = dates

exact_text = int(pd.read_csv(RAW / "ridership_daily.csv").duplicated().sum())
dup = y.duplicated()
who = y[dup].groupby(["mode", y.date.dt.to_period("M")]).size()
say(f"duplicates visible before parsing dates: {exact_text}; after parsing: {int(dup.sum())}\n{who.to_string()}")
decide("daily", f"Whole month filed twice ({who.index[0][0]}, {who.index[0][1]})",
       f"duplicates found only after parsing dates ({exact_text} visible before, {int(dup.sum())} after)",
       "drop the second copy, every value is identical", int(dup.sum()))
y = y[~dup].copy()

bad = y.trips_on_time > y.trips_operated
decide("daily", "More departures on time than were run", "trips_on_time > trips_operated",
       "true value unknown, so trips_on_time set to missing; boardings on the row are kept; "
       "punctuality uses only rows with both counts", int(bad.sum()))
y["trips_on_time"] = y.trips_on_time.astype("Int64").mask(bad)

span = pd.date_range(y.date.min(), y.date.max())
grid = pd.MultiIndex.from_product([span, sorted(y["mode"].unique())], names=["date", "mode"])
missing = grid.difference(pd.MultiIndex.from_frame(y[["date", "mode"]]))
miss = missing.to_frame(index=False)
say(f"\ncalendar: {span[0].date()} to {span[-1].date()}, {len(span)} days x 4 modes = {len(grid)} slots; "
    f"never filed: {len(missing)}\n" + miss["mode"].value_counts().to_string())
runs = []
for m, g in miss.groupby("mode"):
    for _, s in g.date.groupby((g.date.diff().dt.days != 1).cumsum()):
        runs.append((len(s), m, s.iloc[0].date(), s.iloc[-1].date()))
gap = max(runs)
say(f"longest gap: {gap[0]} days, {gap[1]}, {gap[2]} to {gap[3]}")
decide("daily", "Days that were never filed", "rebuilt the full calendar for each mode",
       "left missing, never filled with zero; charts break the line there", f"{len(missing)} slots (0 rows)")
tail = y[y.date >= "2026-09-22"]
decide("daily", "Bus and Ferry stopped filing after 2026-09-21", f"only {len(tail)} of 36 slots filed from 2026-09-22",
       "September 2026 is a partial month: left out of period comparisons, marked on time charts",
       f"{36 - len(tail)} empty slots (part of the {len(missing)})")

# ------------------------------------------------------------------- fare table
f = pd.read_csv(RAW / "fare_revenue.csv")
audit("fare_revenue.csv (as filed)", f, ["month", "mode", "ticket_type"])
say(f"months: {f.month.min()} to {f.month.max()} ({f.month.nunique()}); missing months: "
    f"{len(pd.period_range(f.month.min(), f.month.max(), freq='M')) - f.month.nunique()}")
for col in ["trips", "revenue_pkr"]:
    chk = dashlib.drilldown_check(f, "ticket_type", col, within=("month", "mode"), total_label="All tickets")
    say(f"drilldown_check {col}: summing every row = {chk['sum_all_pct']:.1f}% of parts; "
        f"parts match the published summary: {chk['reconciles']}")
tot = f.ticket_type == "All tickets"
decide("fare", "'All tickets' summary rows sit among the ticket types", "summing every row gives exactly 200%",
       "checked parts equal the summary every month and mode, then removed the summary rows", int(tot.sum()))
f = f[~tot].copy()

# ------------------------------------------------------------- cross-file checks
say(f"\n{'=' * 70}\ncross-file checks\n{'=' * 70}")
say(f"register: {len(d)} rows, population {d.population.sum():,}, households {d.households.sum():,}")
say(f"GeoJSON matched after repair: {d.code.isin(codes).sum()} of 24")
per = d.boardings_annual / d.population * 1000
say(f"boardings per 1,000 residents (divisor population, min {d.population.min():,}): "
    f"{per.min():,.0f} to {per.max():,.0f}, pooled {d.boardings_annual.sum() / d.population.sum() * 1000:,.0f}")
say(f"register boardings {d.boardings_annual.sum():,} vs route table {r.boardings_annual.sum():,} "
    f"(difference {r.boardings_annual.sum() - d.boardings_annual.sum():,})")
ov = dashlib.overlap_factor(r, "route_id", "districts_served", "boardings_annual")
say(f"overlap_factor by district: {ov['attributed_total']:,.0f} = {ov['factor']:.3f}x; "
    f"{ov['units_multi']} of {ov['units']} routes in more than one district, mean {ov['mean_parts']:.2f}, max {ov['max_parts']}")
year = y[y.date.between("2025-09-01", "2026-08-31")]
ret = int(year.boardings.sum())
say(f"returns, 12 months to 2026-08-31: {ret:,} boardings = {ret / d.boardings_annual.sum() * 100:.1f}% of the register")
in_year = miss[miss.date.between("2025-09-01", "2026-08-31")]
typical = year.groupby(["mode", year.date.dt.to_period("M")]).boardings.mean()
est = sum(typical[(row["mode"], row.date.to_period("M"))] for _, row in in_year.iterrows())
say(f"  {len(in_year)} unfiled slots in that year; at each month's usual daily level they would hold about {est:,.0f}, "
    f"against a gap of {d.boardings_annual.sum() - ret:,}")
say(f"r(boardings, population) = {d.boardings_annual.corr(d.population):.3f}; r(rate, population) = {per.corr(d.population):.3f}")
say(f"top 3 by count: {d.nlargest(3, 'boardings_annual').code.tolist()}; top 3 by rate: {d.loc[per.nlargest(3).index, 'code'].tolist()}")
big = d.nlargest(5, "population")
say(f"5 most populous {big.code.tolist()}: {big.area_km2.sum() / d.area_km2.sum() * 100:.1f}% of land, "
    f"{big.population.sum() / d.population.sum() * 100:.1f}% of people")
for label, q1, q2 in [("quarters Q2 2025 v Q2 2026", ("2025-04-01", "2025-06-30"), ("2026-04-01", "2026-06-30")),
                      ("first 3 v last 3 complete months", ("2025-04-01", "2025-06-30"), ("2026-06-01", "2026-08-31")),
                      ("first 6 v last 6 complete months", ("2025-04-01", "2025-09-30"), ("2026-03-01", "2026-08-31"))]:
    ok = y.dropna(subset=["trips_on_time"])
    z = dashlib.rate_decomposition(ok[ok.date.between(*q1)], ok[ok.date.between(*q2)], "mode", "trips_on_time", "trips_operated")
    say(f"punctuality, {label}: {z['change']:+.2f} = within {z['within']:+.2f} + mix {z['mix']:+.2f}; "
        f"every mode fell: {bool((z['groups'].delta < 0).all())}")
say(f"boardings per journey, whole file: {y.boardings.sum() / f.trips.sum():.3f}; "
    f"mean fare {f.revenue_pkr.sum() / f.trips.sum():.1f} PKR; journeys {f.trips.sum():,}; revenue {f.revenue_pkr.sum():,} PKR")

# -------------------------------------------------------- channel plan and palette
say(f"\n{'=' * 70}\nchannel_conflicts() for the Task D screen\n{'=' * 70}")
cc = dashlib.channel_conflicts(CHANNEL_PLAN)
say(f"ok={cc['ok']}  conflicts={cc['conflicts']}\nchannels used={cc['channels_used']}\nredundant (on purpose)={cc['redundant']}")
for name, pal in [("Task D screen", BOARD_PALETTE), ("Tasks B and C (modes)", list(MODE_COLOURS.values()))]:
    for kind in ["deutan", "protan", "tritan"]:
        with contextlib.redirect_stdout(io.StringIO()) as buf:
            vizlib.cvd_report(pal, kind)
        i, j, a, b, de = vizlib.worst_pair(pal, kind)
        say(f"\n{name}\n{buf.getvalue().rstrip()}\n  worst pair {a} / {b}: delta E {de:.1f} ({vizlib.verdict(de)})")

# ------------------------------------------------------------------------ write
d.to_csv(CLEAN / "district_transit.csv", index=False)
r.to_csv(CLEAN / "routes.csv", index=False)
y.sort_values(["date", "mode"]).to_csv(CLEAN / "ridership_daily.csv", index=False)
f.sort_values(["month", "mode", "ticket_type"]).to_csv(CLEAN / "fare_revenue.csv", index=False)
shutil.copy(RAW / "regions.geojson", CLEAN / "regions.geojson")

md = ["# Task A: decisions", "", "| # | File | What | How I detected it | Rule I applied | Rows |", "|---|---|---|---|---|---|"]
md += [f"| {i} | " + " | ".join(str(v) for v in row) + " |" for i, row in enumerate(decisions, 1)]
md += ["", f"Repaired when the true value could be stated (codes, units, labels, dates). Set to missing or dropped when it "
       f"could not. The extra register row is correct but does not belong in the sum.", "",
       f"Two differences I report and do not hide: the daily returns hold {ret / d.boardings_annual.sum() * 100:.1f}% of the "
       f"register's yearly boardings (the unfiled days would hold about the missing amount), and a month-first date parse would accept "
       f"{other + same} slash dates, of which {other} become a different day ({same} have day = month)."]
(HERE / "partA_decisions.md").write_text("\n".join(md) + "\n", encoding="utf-8")
say("\nwrote clean/ and partA_decisions.md")
(HERE / "partA_audit.txt").write_text(log.getvalue(), encoding="utf-8")
