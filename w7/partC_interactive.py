"""Week 7, Task C: the trend chart made interactive (Plotly). Run after partA_process.py.
Writes partC_interactive.html (open in a browser) and partC_default.png (the default state)."""
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import plotly.graph_objects as go

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from partB_charts import MODES, MODE_COLOURS, daily_wide, chart_trend  # noqa: E402
import vizlib  # noqa: E402

TAIL = pd.Timestamp("2026-09-22")
w = daily_wide()
filed = w.notna().sum(axis=1)
full = [str(w.index[0].date()), str(w.index[-1].date())]
dash = dict(zip(MODES, ["solid", "dash", "dashdot", "dot"]))

fig = go.Figure()
for m in MODES:
    for part, keep in [("complete", w.index < TAIL), ("partial", w.index >= TAIL)]:
        s = w.loc[keep, m]
        fig.add_trace(go.Scatter(
            x=s.index, y=s, name=m, legendgroup=m, showlegend=part == "complete", mode="lines",
            connectgaps=False, opacity=1.0 if part == "complete" else 0.4,
            line=dict(color=MODE_COLOURS[m], dash=dash[m], width=1.4),
            customdata=filed[keep],
            hovertemplate=m + ": %{y:,.0f} boardings<br>%{x|%a %d %b %Y}<br>%{customdata} of 4 modes filed"
                          + ("<br><b>INCOMPLETE PERIOD</b>" if part == "partial" else "") + "<extra></extra>"))
for x0, x1, text in [("2026-02-09", "2026-02-22", "Metro: 14 days not filed"),
                     ("2026-09-22", "2026-09-30", "Incomplete filing")]:
    fig.add_vrect(x0=x0, x1=x1, fillcolor="#9AA7B4", opacity=0.3, line_width=0,
                  annotation_text=text, annotation_position="top left")
reset = dict(label="Reset view", method="update",
             args=[{"visible": [True] * len(fig.data)}, {"xaxis.range": full}])
a = w.loc["2026-08"].mean()
fig.update_layout(
    template="plotly_white", height=700, margin=dict(t=170, b=150),
    title=dict(y=0.96, yanchor="top", text=f"Metro now carries {a.Metro / a.Bus:.1f} times as many boardings a day as bus<br>"
                    "<sup>Daily boardings (not journeys) by mode. Gaps are days nobody filed, not zero service. "
                    "Click a mode in the legend to hide it.</sup>"),
    updatemenus=[dict(type="buttons", buttons=[reset], x=1.0, xanchor="right", y=1.13)],
    legend=dict(orientation="h", y=1.04, yanchor="bottom"),
    yaxis=dict(title="boardings per day", range=[0, float(w.max().max()) * 1.1], fixedrange=True),
    xaxis=dict(range=full, rangeslider=dict(visible=True), type="date"))
fig.add_annotation(text="Source: synthetic course data, CDB601220 Week 7. Re-submitted rows removed.",
                   xref="paper", yref="paper", x=0, y=-0.36, showarrow=False, font=dict(size=10))
fig.write_html(HERE / "partC_interactive.html", include_plotlyjs=True,
               config={"displaylogo": False, "doubleClick": "reset"})

# the default state as a picture: the same series, window and markings, drawn without a browser
vizlib.style_defaults()
import partB_charts  # noqa: E402
saved = partB_charts.finish


def as_default(f, _name, _caption):
    saved(f, "partC_default.png", "Default view: all four modes, the full 18 months, nothing filtered.\n"
          "Controls in partC_interactive.html: legend show/hide, date zoom, hover, Reset view.")


partB_charts.finish = as_default
chart_trend()
partB_charts.finish = saved
print("wrote partC_interactive.html and partC_default.png")
