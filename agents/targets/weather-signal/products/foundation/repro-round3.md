---
slug: foundation
target: weather-signal
task: reproduce_must_fix
round: 3
reviewRounds: 3
reproduced: [R3-1, R3-2, R3-3, R3-4]
not_reproduced: []
reviewer: developer-reviewer (separate skeptic; wrote none of the findings)
run: 2026-11-17, 18:41 to 18:55 UTC
---

# Reproduction, round 3: weather-signal foundation

Scripts and raw output are in `products/foundation/scratch/repro3/`. All four items reproduce. R3-1 reproduces at
one phase only and R3-2 reproduces more strongly than written. Nothing committed or sent. Databricks: schema
`workspace.repro_ws_r3` created and dropped in a `finally` on every run; `databricks schemas list workspace`
shows only `default` and `information_schema` afterwards. One throwaway service principal was created per run
(four runs) and deleted in each `finally`; `databricks service-principals list` shows none. No secret printed
or stored. Open-Meteo: 1 call (cost 1.0). Yahoo and Alpha Vantage: none.

## R3-1. Boundary sawtooth and the rule that sets `P`: reproduced, one phase (measured), the rest arithmetic

Command (own script): `python3 boundary.py <body> <fetch hhmm UTC>` on the 18:07 body (`review2/prev-now.json`),
the reviewer's 18:35 body (`review3/prev-1840.json`) and my 18:41 body (`prev-1841.json`, fetched by `fetch_now.py`).

    N=4..7 last real hour, in (v - 24N) terms: 11-17 05:00 in all three bodies
    offset to fetch, N=4..7: 13.1 h (18:07)  13.6 h (18:35)  13.7 h (18:41)
    offset to fetch, N=3:    16.1 h           16.6 h          16.7 h

The boundary stays at one absolute hour and its distance from the fetch grows with the clock, one hour per
hour. That is the rising half of the sawtooth. Not measured: the drop when the next run is served and the
22.4 h worst case, because the clock cannot be moved to another phase and the three bodies share one. The
sentence in the plan itself (16.4 h plus one 6 h cycle = 22.4 h) gives the rest by arithmetic: fetch times
00:40, 06:40, 12:40 and 18:40 are equal modulo 6 h, so the four "phases" sample one point of the cycle, and
`max(20, 16.4 + 4) = 20.4 h` is 2 h under 22.4 h. `lead_rule.py` computes the `P = 28` case: the lead-`k+2`
value for the last hour of `t + k` is invisible at 00:30, 01:30 and 02:30 UTC, for every horizon. Measured
status: growth measured; the wrap-around and the 22.4 h figure expected, not measured.

## R3-2. `MODIFY` and `SET TBLPROPERTIES`: reproduced, run as a second identity (measured), and the finding understates it

The workspace allowed every step: `service_principals.create`, an OAuth secret through the secrets proxy,
`GRANT USE CATALOG, USE SCHEMA, SELECT, MODIFY`, `CAN_USE` on the warehouse. One refusal: the principal could
not call the SQL API until given the `databricks-sql-access` and `workspace-access` entitlements (the first
two runs failed there; the SCIM `PATCH` in `r32c.py` and `r32d.py` fixed it). Run as the principal with
`SELECT` and `MODIFY` only (`r32d.out`), on an append-only table:

    INSERT                                   OK
    UPDATE                                   ERR DELTA_CANNOT_MODIFY_APPEND_ONLY
    ALTER TABLE ... SET TBLPROPERTIES ('delta.appendOnly'='false')   OK
    UPDATE after the unset                   OK
    DROP CONSTRAINT on a constraint the owner created   OK
    ADD CONSTRAINT                           OK
    DROP CONSTRAINT                          OK
    DROP TABLE                               ERR PERMISSION_DENIED (needs MANAGE)

The `SET TBLPROPERTIES` half reproduces. The finding's other half does not: it says `DROP CONSTRAINT` and
`ADD CONSTRAINT` are refused to a `MODIFY` writer, and in this workspace both succeeded, including dropping a
constraint the owner created. The docs text it cites (`docs.out`) lists `SET TBLPROPERTIES` under `MODIFY` and
says other operations need ownership; the run disagrees for the constraint operations. So I2 row 4's "ALTER
TABLE is refused" is false for all three, not one, and `test_writer_privileges` would go red on all three
assertions. Measured on Free Edition, one workspace, one table; not checked on a paid workspace.

## R3-3. `check` allowlist and a clustered table: reproduced (measured)

Command (own script `r33.py`): `CREATE TABLE ... CLUSTER BY (as_of)` with `appendOnly`, `ADD CONSTRAINT`,
`INSERT`, insert-only `MERGE`, `OPTIMIZE`, `VACUUM`, then `DESCRIBE HISTORY` (`r33.out`):

    0 CREATE TABLE, 1 ADD CONSTRAINT, 2 WRITE, 3 MERGE, 4 OPTIMIZE, 5 OPTIMIZE, 6 LIQUID TAGGING,
    7 VACUUM START, 8 VACUUM END

`LIQUID TAGGING`, `VACUUM START` and `VACUUM END` are not in the allowlist at plan.md line 400. Read against
that line, the first maintenance run fails `check`. (Two `OPTIMIZE` versions appear, the second a post-optimize
compaction; both are allowlisted.)

## R3-4. Lead rule at 03:30, 11:30, 21:30 under `P = 24`: reproduced (computed from the plan's formulas)

Command: `python3 lead_rule.py` (`known_at = v - 24N h + P`, last hour of day `t + k`, `k = 0..6`).

- Fixed rule `k+2` and smallest usable lead are the same at all three instants: `[2,3,4,5,6,7,8]` for horizons 0 to 6,
  and the fixed value is visible at all of them. The "smallest-usable lead per hour" mutation differs only at
  23:30 (`k+1`), which no listed case uses. At `P = 20` it differs from 19:30 to 23:30, so 21:30 would catch it.
- Equality half: target 2026-11-21 at 21:30 on 11-17 is horizon 4, lead 6; at 03:30 on 11-18 it is horizon 3,
  lead 5. The plan's `lead(k) = k + 2` gives different leads, so "the same values as 21:30 the previous
  evening" fails on a correct build if read as equal features. If read as "the values that evening's knowledge
  allows", the wording is ambiguous and the test needs the lead column asserted instead.
- The `P = 28` rows of the same script reproduce the R3-1 invisibility (00:30 to 02:30).

## Round

Round 3; `reviewRounds` = 3. Four items reproduced, so they go back to the Engineer and the Lead opens round 4
from `break_change`.
