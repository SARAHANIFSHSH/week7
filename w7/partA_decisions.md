# Task A: decisions

| # | File | What | How I detected it | Rule I applied | Rows |
|---|---|---|---|---|---|
| 1 | register | District code typed wrong (d13, 'D 20') | join to GeoJSON matched only 22 of 24 | remove spaces and use capital letters; the district name confirms each one | 2 |
| 2 | register | Extra row D00 Qilabad Capital Territory dropped | no polygon for this code; its point lies inside D17 | not one of the 24 districts, so it is not in any total (population would be 60,747,000) | 1 |
| 3 | register | boardings_annual filed in thousands: D05, D15, D23 | under 1 boarding per resident per year; all other districts are above 4 | multiply by 1,000 (value is then precise to the nearest thousand) | 3 |
| 4 | register | fare_concession_pct filed as a fraction: D02, D10, D18, D22 | values below 1 in a percent column | multiply by 100 | 4 |
| 5 | register | road_km = -1 (D06, D16) | negative length | it is a code, set to missing (not zero); row kept | 2 |
| 6 | routes | Same mode typed three ways (BRT, brt, Bus Rapid Transit) | value_counts() shows 6 labels for 4 modes | map all to BRT | 3 |
| 7 | routes | punctuality_pct = 999 | a percentage above 100 | code, set to missing; row kept | 3 |
| 8 | routes | cost_recovery_pct = 0.0 | these routes carry millions of boardings, so zero fare money is not possible | code, set to missing; row kept | 2 |
| 9 | daily | Two date formats in one column (YYYY-MM-DD and DD/MM/YYYY) | pattern match; 230 of them have a first part above 12 | parse each format explicitly, day first for the slash dates | 385 |
| 10 | daily | Whole month filed twice (Bus, 2026-05) | duplicates found only after parsing dates (23 visible before, 30 after) | drop the second copy, every value is identical | 30 |
| 11 | daily | More departures on time than were run | trips_on_time > trips_operated | true value unknown, so trips_on_time set to missing; boardings on the row are kept; punctuality uses only rows with both counts | 7 |
| 12 | daily | Days that were never filed | rebuilt the full calendar for each mode | left missing, never filled with zero; charts break the line there | 63 slots (0 rows) |
| 13 | daily | Bus and Ferry stopped filing after 2026-09-21 | only 18 of 36 slots filed from 2026-09-22 | September 2026 is a partial month: left out of period comparisons, marked on time charts | 18 empty slots (part of the 63) |
| 14 | fare | 'All tickets' summary rows sit among the ticket types | summing every row gives exactly 200% | checked parts equal the summary every month and mode, then removed the summary rows | 72 |

Repaired when the true value could be stated (codes, units, labels, dates). Set to missing or dropped when it could not. The extra register row is correct but does not belong in the sum.

Two differences I report and do not hide: the daily returns hold 96.8% of the register's yearly boardings (the unfiled days would hold about the missing amount), and a month-first date parse would accept 155 slash dates, of which 137 become a different day (18 have day = month).
