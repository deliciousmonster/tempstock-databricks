# Reproduction, round 1: weather-signal foundation

Reviewer who did not write the findings. Commands run before reasoning was read. Run 2026-11-17 about 17:45 to 17:55 UTC on darwin, profile `weather-signal` (Free Edition), Serverless Starter Warehouse. Scripts and raw output: `scratch/repro/` (`r.py`, `r.out`, `r2.py`, `r2.out`, `m1.json`, `m8.sh`, `m8.out`). Throwaway schema `workspace.repro_ws_r1` was created twice and dropped both times (`SHOW SCHEMAS ... LIKE 'repro_ws_r1'` returned nothing).

Round number for `reviewRounds`: 1.

## Summary

| Item | Result |
|---|---|
| M1 ERA5 lag | reproduced |
| M2 `as_of` undefined | reproduced (absence, by grep) |
| M3 forged canary | reproduced (predicate evaluation; pipeline not built) |
| M4 recommendations invariants | split: signal_action leg reproduced; concurrent duplicate-key leg NOT reproduced |
| M5 landing key collision | reproduced (key and Files API); unvalidated-first-writer leg by grep only |
| M6 setup idempotence | reproduced |
| M7 bundle validate without credentials | reproduced |
| M8 Yahoo 429 | reproduced |
| framing 1 sha2 drops every row | reproduced |
| framing 2 append-once not enforced | reproduced |

## M1 reproduced

Command: the curl in the finding, run at 17:46 UTC 2026-11-17. Output: `temperature_2m_mean` is non-null for 11-05 to 11-11 and `null` for 11-12 to 11-17. The plan's rule (`D + 5 days, 00:00 UTC`) makes 11-12 known at 11-17 00:00, which is 17 hours before the null answer. One sample, as the finding says.

## M2 reproduced (absence)

`grep -n -i "as_of grid\|as_of =\|top of the hour\|fetched_at" plan.md` returns lines 61, 176, 188, 260, 317, 500, 502, 513; none defines an `as_of` grid, a column, or its offset from the hour's ingest. Plan line 193 calls `h{HH}` "the `as_of` hour" without saying whether it is the fetch hour or the next. This item shows a missing definition, which a grep can only show as absence; the fix is a design statement, not a measurement.

## M3 reproduced (predicate level)

`grep -n "known_at <= fetched_at\|max_input_known_at <= as_of\|forged" plan.md` returns plan lines 260, 266, 332, 504, 517. A forged early `known_at` can only satisfy both listed expectations. SQL run on the warehouse with `known_at = 2026-11-10`, `fetched_at = as_of = 2026-11-17 12:00`, true `known_at = 2026-11-18`:

    silver_exp_pass=true  gold_exp_pass=true  truly_lookahead=true

Neither expectation fails on the forgery, so line 517 ("forged `known_at` fails the update") cannot be satisfied by the expectations as written. The pipeline itself does not exist; this evaluates the plan's predicates only.

## M4 split

signal_action leg reproduced. `grep -n "signal_action" plan.md` shows it is a column the agent supplies. On a table with the plan's `never_flip` and `downgrade_named` CHECKs, `INSERT ('buy','buy',NULL)` was accepted (r2.out). A row whose `signal_action` disagrees with what the gold function computed passes both CHECKs, so they enforce consistency between two agent-supplied columns only.

Concurrent duplicate-key leg NOT reproduced. Six threads ran an insert-only `MERGE ... WHEN NOT MATCHED THEN INSERT *` for one key against a plain Delta table. One committed; five failed with `DELTA_CONCURRENT_APPEND.ROW_LEVEL_CHANGES`; the table held one row (`r.out`). Default isolation prevented the duplicate in this run. Caveat: one 6-way race on a SQL warehouse; timing was not forced, and the plan's writers (Mac and job) were not the clients. The plan's text still lacks any writer exclusion (`grep -i "concurrent\|flock\|lock"` finds only job and upload concurrency), but the duplicate itself is not shown.

## M5 reproduced (key and Files API legs)

Plan line 193 gives `key = h{HH}` for hourly live feeds, with the path `{source}/{yyyy}/{mm}/{dd}/{key}.json`, so every request in that source and hour maps to one path. On a scratch volume, three distinct payloads uploaded to `open-meteo/2026/11/17/h14.json` with `overwrite=False`: one accepted, two refused (`The file being created already exists.`), content kept `{"metro":0}`. Fifty metros would lose 49 envelopes per hour. The "unvalidated first writer" leg rests on plan line 257 (validation in the bronze table, after landing) and was not run.

## M6 reproduced

`CREATE TABLE IF NOT EXISTS` then `ALTER TABLE ... ADD CONSTRAINT action_valid`, run twice: the second run fails with `DELTA_CONSTRAINT_ALREADY_EXISTS`. A table created without the ALTER (the state after a failure between statements) accepted `('a','bogus')`. Setup as written is not rerunnable and leaves an unconstrained table on a partial run.

## M7 reproduced

`env -i PATH="$PATH" HOME=<empty dir> databricks bundle validate -t dev` in `scratch/review/b`: `Error: failed during request visitor: default auth: cannot configure default credentials ... Found 1 error`. CLI v1.26.0. This is the same host-only bundle as the finding, with a fresh empty HOME.

## M8 reproduced

The finding's curl, with its browser User-Agent, three calls spaced two minutes apart: 17:46:43 `429`, 17:48:44 `429`, 17:50:44 `429`. The plan's 2 s, 8 s, 30 s backoff spans about 40 s and would not have outlasted a block that was still in force after four minutes. The retry-budget arithmetic is from the plan text; the block length was observed to exceed it only on this one IP and window.

## Framing 1 reproduced (sha2 drops every row)

An envelope with `body_sha256` computed over the original body bytes and `body` as a JSON object, read by `read_files(..., format=>'json')`:

    body: struct<b:struct<a:array<double>,z:double>,c:string>
    sha2(body,256)                   -> DATATYPE_MISMATCH (sha2 requires BINARY)
    sha2(to_json(body),256)=body_sha256 -> false   (to_json: {"b":{"a":[0.1,2.0],"z":1.0},"c":"x"})
    rows kept by that predicate      -> 0

Keys were reordered and `0.10` became `0.1`. As written (`sha2(body)`) the expectation does not even resolve; any re-serialization fails the match. `test_raw_envelope.py` (hash in Python) would stay green. Read_files stands in for Auto Loader; Auto Loader with schema inference was not run.

## Framing 2 reproduced (append-once not enforced)

On a table without `delta.appendOnly`, with the plan's CHECK set: `UPDATE ... SET action='hold'` changed the row, `DELETE` removed it (count 0). Control with `'delta.appendOnly'='true'`: `UPDATE` and `DELETE` fail with `DELTA_CANNOT_MODIFY_APPEND_ONLY`; an insert-only `MERGE` for an existing key was accepted and inserted 0 rows, so the framing review's open question (is insert-only MERGE allowed on an append-only table) is answered yes on this warehouse.

## Caveats

- Design-level items: predicates and platform behaviors were exercised; none of the planned code exists.
- M4's duplicate-key claim did not reproduce; do not send that leg back.
- Yahoo behavior is one machine, one IP, 17:46 to 17:51 UTC.
