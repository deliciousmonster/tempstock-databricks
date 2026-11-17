# Design review, round 4: crewkit-usage-hook

Read against `plan.md` (round 4) and crewkit 50bc13b (read-only; `git status` clean). Scratch:
`<scratchpad>/r4` (`scan.py`, `truth.py`, `all.py`, `rule.py`, `nano.py`, `flip3.py`, `ck/` a hand-patched copy of
the base, `proj/` the Haiku project). Measured on darwin, Claude Code 2.1.326, load average 13 to 42 (shared box,
so timings are upper bounds), unless marked "read from the source" or "expected". Nothing under `~/.claude` was
edited by hand; the two Haiku calls wrote their own transcript there, as Claude Code does. Output held counts and
offsets, no transcript content.

## Verdict

No must-fix item. Nothing found breaks the stated contract (print for the right crew, silent otherwise, silent past
budget, silent on error). R3-M1 and R3-M2 are closed in the design; S1 to S7 are closed in the design, with test
caveats under should-fix. Seven should-fix items, two of them about tests that can stay green on the defect they name.

## Job 1: round 3 items

| Item | Status | Basis |
|---|---|---|
| R3-M1 symlinked interpreter | closed | Wrapper fixture in the test preamble, P2, P9, P12, D1, L1; the round-3 repro (`repro-round3.md`) already showed the wrapper imports under `-I`. P2 keeps its control: a positive line, so a silent hook fails. C1 and C2 read real clones and need none |
| R3-M2 per-run `others` | closed | `start_at`, `other_at`, `checked_at` are state; the rule `other_at` absent or `< start_at` holds on a run with no new prompt. U8 is three runs and its mutations (drop `other_at`; evaluate on the run's new bytes) both turn run 3 red. Read from the source, not run: `stopline` does not exist |
| S1 rounding | closed in design | Integer nano-dollars. Measured below (nano vs `report`). U1b needs its fixture, see S-A |
| S2 `splitlines` | closed in design | `rows` splits on `"\n"`; U1 holds the U+2028 row; R4. Invalid UTF-8 differs (S-G) |
| S3 U12 reads | closed in design | P11 with an audit hook. Misses `os.listdir` (S-E) |
| S4 L1 and `$HOME` | closed in design | Throwaway crew name, real `HOME`, `finally` uninstall and folder removal |
| S5 first Stop on a long crew session | closed | Backward search, measured and checked against a forward ground truth, below |
| S6 Skill-tool start, leading space | closed | Both in "What this does not do"; U2b |
| S7 no signal when the hook cannot run | closed in design | `--check`, `doctor` row, P12, D1 |

## Job 2: breaking round 4

### Backward search on the two large transcripts (measured)

`backward_bench.py` rerun with `python -I`, read-only, no content printed:

| Transcript | Skill | Backward s | Windows | Cycle rows |
|---|---|---|---|---|
| 105 MiB (110,716,579 B) | `employ` | 0.043 | 1 | 390 rows from byte 109,809,358, parsed in 5 ms |
| 105 MiB | `developer` | 0.138 | 14 | none |
| 308 MiB | `employ` | 0.575 | 39 | none |
| 308 MiB | `developer` | 0.357 | 39 | start at byte 598,792; 114,453 rows parsed in 1.73 s |

Correctness: a forward scan (`truth.py`, rule copied from `report`) gives the same start offset on both
transcripts. `all.py` compared the bench's start with the forward start on every main transcript over 20 MB
(12 files, both skills, 24 comparisons): 0 mismatches. The plan says the 105 MiB cycle holds 223 rows; the rerun
parsed 390. Same start offset as the forward truth, so the figure in the Speed table is the stale one.

### Real data against the rule (measured)

All main transcripts: typed prompts that pass the cycle rule are 9 `developer` and 89 `employ`, every one a
`<command-message>` command row; 0 plain-text starts and 0 with the marker embedded. 276 compact-summary rows pass
`usage.prompt` as typed prompts; none passes the cycle rule.

Constructed rows through `usage.prompt` and the copied rule (`rule.py`): a command row whose args mention `/employ`
starts developer only; plain text with `/employ` in a code fence or after `>` starts nothing; a typed prompt holding
a literal `<command-name>/employ` mid-sentence starts employ; `/employer of record` starts employ; a command row whose args
quote `<command-name>/employ` starts both crews in one row (S-C).

### Resume and compaction (measured, 2 Haiku calls)

Scratch project, `--setting-sources project`, Stop hook logging inode, size and a hash. Call 1 `claude -p "say ok"`;
call 2 `claude -p --resume <id> "/compact"`. Same session id, same inode, size 178,184 to 209,447, and the hash of
the first 178,184 bytes is unchanged: compaction appends a `compact_boundary` row, the summary row
(`isCompactSummary`) and the `<command-name>/compact` command row; it rewrites nothing. The compaction call wrote no
assistant usage row, and no Stop fired for `/compact`. So the hash-and-discard path is not reached by resume or
compaction on 2.1.326; it guards a rewrite this version does not do. Its cost, if reached, is S-B.

### Nano-dollar sums against `report` (measured)

`nano.py`, 72 sessions under 40 MB, each with its agent files, composed as `report` does (round per file, add, round)
against nano-dollars summed and divided once: 22 differ at the fourth decimal, the largest by $0.0003, and 0 differ in the
printed cents. A copy of 50bc13b with `walk` and `report` totalling in nano-dollars (`ck/`) passes crewkit's 187
tests, developercrew's `tests/test_usage.py` (6) and employmentcrew's (3). So "expected to leave them green" is now
measured for those three suites. State size on the 308 MiB session: 59,489 call keys, 1.9 MB of JSON, 5.4 ms to load.

### Tests as now written

- U1b: 50 shuffles of call order alone cannot go red under a float sum on Python 3.12 or later, where `sum()` is
  compensated. Grouping by file does flip it (13,772 of 20,000 groupings on the case below). The plan says the case
  is "taken from `review-design-r3.md`", which holds no values (S-A).
- U8 covers the forward split only. Nothing runs the rule on the backward first run, where `other_at` is rebuilt from
  the rows after the start (S-D).
- P2, P3 and P6 run the hook with the real `~/.config`; `others` then holds the box's installed skills (S-F).
- U17 counts `json.loads`; a parser that uses `raw_decode` evades it.
- Every other row of the table has a mutation that turns it red as written, read from the source, not run (no code
  exists).

## should_fix

- **S-A. U1b has no fixture.** Take this 10-call cycle (found by `flip3.py`, seed 7; float summation by `+=` in the
  given order against the reverse or a split sum prints a different cents figure; nano prints `$0.40`). Calls, as
  `(model, input, output, cache_read, cache_creation)`: haiku-4-5 (50, 1921, 5000, 900); opus-5 (14, 1725, 26400, 4900);
  opus-4-8 (650, 1251, 6600, 2800); opus-4-8 (34, 7, 23800, 2900); haiku-4-5 (300, 1486, 25900, 200); opus-5
  (36, 1857, 14700, 1600); opus-4-8 (1650, 639, 21900, 2100); haiku-4-5 (200, 1446, 3000, 900); opus-4-8 (55, 1183,
  1800, 2700); opus-5 (170, 1095, 25600, 100). Spread them over several files and assert the text over groupings, not
  only over call order. Run the mutation with both `+=` and `sum()`.
- **S-B. A discarded state is not "no state".** Step 3 says the count restarts at byte 0, step 4 says the backward
  search runs "with no state". Say which. Forward from 0 on the 308 MiB `developer` session parses 114,453 rows, so a
  rewritten transcript would go silent for several replies; the backward search avoids that.
- **S-C. A tie and an unspecified exclusion.** One row that starts both crews gives `other_at == start_at`, so both
  hooks stay silent. Say so, or name which crew wins. Say also that `others` drops the argument skill (the hook
  knows only `{skill}`, not a crew name); a set holding its own skill never prints, since its own start row equals
  `other_at`. P8 has no manifest for the running crew. Add one.
- **S-D. Add U8b.** No state; a transcript holding `/developer` then `/employ`; first run silent; then an own start
  prints. Without it the backward path's `other_at` is unpinned.
- **S-E. P11 records `open` and `os.scandir` only.** Measured: `os.listdir` raises its own audit event, `os.stat`
  none (`aud.py`). Record `os.listdir` as well, and read agent files through the same 8 MB windows as the Lead
  (step 5 does not say), so the deadline check can fire inside a large file; the largest agent file on the box is 58 MiB.
- **S-F. Pin `HOME` to a temporary folder in every process test except L1.** Otherwise `others` depends on what is
  installed on the box running the suite.
- **S-G. Two statements the plan gets wrong.** (1) "Never shown when it is incomplete" against U11, which prints
  while a `.meta.json` is unreadable; 3 of 1,734 agent files on the box have no meta at all and never count. Reword
  the invariant to "complete for the agents whose metas are readable". (2) "Expected to finish in two replies" on the
  308 MiB session: its 534 agent files are 1,270 MiB, about 5.4 s at 236 MiB/s on a sample, plus the Lead's 1.7 s, so
  about five replies at 1.5 s each, each adding up to 1.5 s of synchronous latency. Expected, not run on the hook.
  Also name two parity gaps with `report`: `rows` decodes with `errors="replace"` while the hook parses bytes (0 files with
  invalid UTF-8 on the box), and a compaction's own call leaves no usage row, so neither counts it.

## simplify

Nothing to cut. `checked_at` earns its place (U9); the prefilter plus backward search is 0.04 to 0.6 s against 9 to 14 s.

## What ran

Measured: bench rerun on two transcripts; forward ground truth on 24 cases; the rule over all main transcripts
(counts only); `rule.py`; `nano.py` over 72 sessions; a nano-patched copy of the base under three test suites; the
agent-file census; the audit-event probe; 2 Haiku calls. Read, not run: `stopline`, which does not exist; the
state fields, L1 flow, U8, P2 and the mutations. Not run: second opinion, interactive terminal, remote view. A
must-fix would bind only after a separate skeptic reproduces it; none is raised.
