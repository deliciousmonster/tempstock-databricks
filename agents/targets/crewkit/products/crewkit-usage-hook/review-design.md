# Design review: crewkit-usage-hook

Read against `plan.md` (written 2026-11-17) and crewkit at 50bc13b. Probes ran on darwin in a scratch folder
(`<scratchpad>/rv`) with copies of transcripts; `~/.claude/settings.json` and the crew clones were not touched.
No `claude -p` call was needed. Every figure below is measured unless marked "read from the source" or "expected".

## Verdict

Do not build as written. The incremental design holds up against partial lines, concurrent Stops and the
fail-open paths, but the invariant sentence is false on real transcripts, one test cannot go red, and the
install-time failure path can show an error after every reply. Two must-fix items; the rest are cheap.

## must_fix

### M1. "Counts each API call of the cycle once" and "every subagent spawned since" do not hold on this box

Section: The invariant; Design step 4; test U1 (the oracle is `report`, which has the same two gaps).

1. Fork subagents (`"isFork": true` in `.meta.json`) replay the parent's rows into their own file, so one call id
   appears in the Lead's file and in the fork's, or in several fork files. `report` and the plan's per-file `seen`
   count each copy. Measured on one session: 94 call ids sit in more than one file; per-file totals exceed
   globally de-duplicated totals by 0.3% (10.9M of 4.16G tokens). Another session: 1 id in four places.
2. Agents spawned by a subagent (`spawnDepth` 2, `parentAgentId` set) carry a `toolUseId` that lives in the
   parent agent's file, not the Lead's, so step 4's membership test never selects them. `report` counts 631 of
   645 agent files on that session; the 13 depth-2 files hold 55M tokens, and about 106M agent tokens (3%) are
   missing from `report`'s total. Same pattern on two other sessions (0.1% to 1.6%).

The figure printed is a lower bound that agrees with `developer usage --line`; it does not satisfy the stated
invariant, and U1 cannot see it because it compares against the code that has the gap.

Fix one of two ways: (a) keep `report` as the oracle and rewrite the invariant to say "per file, agreeing with
`report`, nested agents not included", or (b) keep one `seen` set across the Lead and every agent file and select
an agent when its `parentAgentId` is a selected agent. Add a unit case with a fork file that replays two parent
rows and a depth-2 agent; it must fail on a per-file `seen`.

Reproduce (read-only):
```sh
cd ~/.claude/projects && ~/Developer/crews/developercrew/.venv/bin/python -I - <<'E'
import glob,json
from pathlib import Path
from crewkit import usage
for key in ('ffe2a3517ecc','1df6781ddb1a'):
    s=[x for x in glob.glob('*/*/subagents') if key in x][0]; sess=Path(s.rsplit('/subagents',1)[0]+'.jsonl')
    rep=usage.report(sess,'all',top=0)
    files=glob.glob(s+'/agent-*.meta.json')
    print(key,'files',len(files),'counted by report',rep['total']['n_agents'],
          'depth>1',sum(json.load(open(m)).get('spawnDepth',1)>1 for m in files))
E
```
(prints 645 vs 631 with 13 depth-2 on the first session.)

### M2. P4 cannot go red; the 3 s alarm is untested

Section: Tests, P4; Design step 1 vs step 7.

Step 1 admits only a regular file. A FIFO is not one, so the hook returns silent before any read and the P4
subprocess exits 0 in milliseconds with or without `setitimer`. The stated mutation ("remove the alarm") leaves
P4 green.

Reproduce: `mkfifo f.jsonl; python3 -c "from pathlib import Path; print(Path('f.jsonl').is_file())"` prints `False`.

Fix: drive the alarm from a path that passes step 1, such as a subprocess that runs
`python -I -c "import crewkit.stopline as s,time; s.feed=lambda *a: time.sleep(9); s.main()"` and assert exit 0
inside 3.5 s; or drop the alarm (see simplify S1) and drop P4 with it.

## should_fix

1. **A state file trusts a rewritten transcript.** Identity is path, `st_dev`, `st_ino` and `size >= offset`.
   A rewrite in place keeps all four. Probe with the prototype: a transcript of 200 counted tokens rewritten in
   place to a larger file whose true total is 28 prints 207. Whether Claude Code rewrites a transcript in place
   (compaction, rewind, fork clean-up) was not observed, so this is expected, not measured. Cheap guard: store a
   hash of the 64 bytes before the offset and compare on load; a mismatch is the existing "discard and recount"
   path. Add it to U5 as a third case.
2. **Install order can put an error under every reply.** The plan names it: hook written while the venv still holds
   0.14.1, so `python -m` exits 1 with "No module named". A tag bump in the same commit does not help a user who
   runs `developer install` before `uv sync`; likewise a moved clone gives exit 127. Both are non-blocking hook
   errors shown to the owner on each reply. Append `|| true` to the declared command (shell text, like the other
   hooks); it also guarantees the plan's "never exit 2" (exit 2 on Stop sends the model back to work) independent
   of the module. C1 and C2 still assert equality with `COMMAND`.
3. **State growth and work for sessions that never ran the crew.** At user scope the hook runs in every session on
   the box (73 transcripts, 3,695 agent files here) and writes a state file for each, per command. Say in step 2
   that `seen` and the agent maps are kept only after the cycle starts; the prototype keeps `seen` from byte 0. The
   plan's "never pruned" note is also the only cleanup: prune files in the folder older than 30 days on each run
   (the folder is crewkit's own), and add a test. Name the file without the slash: `<session>-<command>` with
   `command = "/developer"` is a path separator; use `developer` (the command stripped of `/`).
4. **First Stop after install on a long session costs 1.5 s per reply, twice.** A 110 MB to 164 MB non-crew session
   needs several replies to catch up (1.5 s budget, two crews' hooks each doing their own pass), and nothing
   prints meanwhile. A byte search for `<command-name>/developer` and a leading `/developer` before parsing rows
   would let a no-cycle session finish in one cheap pass. Expected, not measured on the hook itself.
5. **An 8 MB window with no newline never advances.** Step 3 cuts each window at its last newline; a row larger
   than 8 MB gives `end = 0` and the offset stays put every reply. The largest row on the box is 2.6 MB, so this
   is a latent stall (images in tool results). Grow the window to the next newline when none is found. Add a unit
   case with a 9 MB row.
6. **Corrupt `.meta.json` silences the hook for good.** Step 4 reads it once with `json.loads`; an empty or
   half-written file (the "files appearing late" case) raises into the outer `except BaseException`, and the next
   reply hits it again if the file stays bad. Skip an unreadable meta and retry it next run. Add a unit case.
7. **Temporary state file name.** The plan does not say it is unique. Two Stops on one session (a blocking Stop hook
   re-fires; `claude --resume` of one id twice) share a name and one `rename` can move the other's half-written
   file. Use `tempfile.mkstemp` in the folder.
8. **Disarm the alarm before printing.** `os._exit(0)` from the handler in the middle of the `print` truncates the
   JSON object and exits 0, which Claude Code reads as invalid hook output. Cancel the timer, then print and flush.
9. **Sequence the release.** The plan drops the Lead's typed line in the same release and defers the interactive
   check to "the first `/developer` cycle after release". If the TUI does not show a `systemMessage` after the
   reply, the owner loses the line entirely. Measured so far: stream-json shows it as an informational message;
   text mode shows nothing; the interactive terminal is unmeasured. Run one interactive `claude` in a scratch
   project with the probe hook before the Lead-text edits merge, and keep the typed-line instruction in the Lead
   text until it is seen.
10. **Test gaps with no red.** Nothing drives the manifest reader that builds `others` (U8 passes the set in):
    add a process test with a temporary `HOME` holding two `install.json` files, one unreadable. Nothing covers
    nested agents, forks, a rewritten file (see M1 and item 1), or a session where the same Stop fires twice with no
    new bytes (U9's "last row read in this run" check would call that a mismatch; compare against the last row
    seen across runs, or skip the check when no rows were read).
11. **`last_assistant_message` check.** I checked the worry that it fails on replies with no text: 8 of 5,626
    `end_turn` calls on the box have no text block (thinking only), so it is rare. Keep the check; a mismatch costs
    300 ms and one missing line.

## simplify

- **S1.** The cooperative 1.5 s deadline already bounds every read of a regular file, and step 1 excludes the one
  input the hard alarm was written for (a FIFO). The alarm defends only a stalled read of a local file under
  `~/.claude`. Either drop `setitimer`, `os._exit` and P4, or keep them and fix P4 (M2). Not both half-done.
- **S2.** `others` plus its manifest scan is the only non-obvious subsystem. A `usage_line` key was rejected for a
  spec change, but a second crew's hook printing a second line in a session that ran both is the failure to avoid,
  and no smaller change prevents it. Keep it, with the process test in should_fix 10.
- **S3.** Nothing else strips. The `_tally` extraction, the stdlib-only module, the venv interpreter and the
  `-I` flag each earn their place (`-I` checked: with a planted `crewkit/` in the working directory, plain
  `python -m` imports the planted package; with `-I` it does not, so P2 can go red).

## What ran and what did not

- Measured: transcript row sizes (max 2.6 MB across 73 sessions); id overlap between main and agent files on 44
  sessions; `report` coverage against agent files on three sessions; FIFO `is_file`; planted-package import with and
  without `-I`; the in-place rewrite against the prototype's identity check; end_turn calls with no text; install
  manifests under `~/.config` (the `others` set would be `{"/employ"}` for developercrew).
- Read from the source, not run: `install._hook_groups` writes a matcher-less group; `spec.load_spec` accepts it.
- Not run: the module (it does not exist), the interactive terminal display, concurrent Stops, a resumed session
  with a new id. A second opinion on another provider was not requested.
- A must-fix binds only after a separate skeptic reproduces it from the command given.
