# Task C: interaction contract

**View:** the daily boardings chart from Task B, in `partC_interactive.html`.

**Default state.** Before anyone touches it, it says that metro now carries about 2.5 times as many boardings a day as bus (August 2026), with all four modes shown over the full 18 months.

**Controls**

| Control | What it changes | What it does not change | Way back |
|---|---|---|---|
| Legend click | Hides or shows one mode (double-click shows only that mode) | No values, no y-axis. No total is ever drawn | Click again, or **Reset view** |
| Range slider and drag zoom | Which dates are on screen | The y-axis stays at zero to the same top value, so a zoom cannot make a small change look big | **Reset view**, or double-click the chart |
| Hover | Shows date, boardings and how many modes filed that day | Nothing | Move the mouse away |

The title is fixed. It is about August 2026 and does not change with the zoom or the legend.

**The wrong conclusion the control makes easy.** A reader can zoom to the end of September 2026, where Bus and Ferry lines stop, and decide that those services stopped or that network ridership collapsed. They only stopped filing. What I did:

- The period from 22 September is shaded and marked "Incomplete filing", and the shading stays when zoomed.
- The lines still filed in that period are drawn faded.
- Hover says how many of the 4 modes filed, and "INCOMPLETE PERIOD".
- Lines are not joined over missing days, including the 14-day metro gap, which is also shaded.

**What the view does not allow.** There is no district filter. Routes cross several districts, so district views would add up to 3.096 times the real total. These lines count boardings, not journeys: one journey with a change of vehicle counts twice.
