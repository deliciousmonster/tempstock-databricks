# yeti agents/developer/ vs the current record (read-only, 2026-11-20, main checkout)

Method: sha256 of every file in agents/developer/ against every non-symlink file under the rest of agents/ (23,337 files); for non-matches, line-level overlap against all current text, then key-fact greps. Scripts and lists: scratchpad cur.sha, dev.tsv, nomatch.txt.

## Tracking and size
- `git ls-files agents/developer | wc -l` = 3316 (3307 regular files on disk, 9 evidence-<date> symlinks). 82 MB on disk, 81 MB of it evidence/ (3028 tracked files).
- The current record (state/, knowledge/, journal/, evidence/, targets/, tools/, archive/) is NOT tracked here: .git/info/exclude has `/agents/`; only 60 files outside developer/ are tracked (knowledge/*-manual.md, knowledge/learnings/*, mcp-knowledge-base.md). Archiving developer/ is therefore the only git-visible change; the current record is not in git history in this checkout.
- Last commit touching developer/: 49a69386f (2026-10-27). Its own state.md was last committed 2026-10-17 and is stale; the live Lead state is agents/state/state.md.

## Lift
- developer/MIGRATION.md (2026-10-16) describes the local-yeti fold-in and the rename to agents/developer/; it does not say it was lifted into the current layout.
- The lift is recorded in agents/archive/path-moves.md ("Path moves, 2026-10-28": record moved up from agents/developer/ into agents/; maps every developer/ path to its new path). archive/MIGRATION.md is a byte copy of developer/MIGRATION.md. The move was a copy, not a git mv: developer/ was left behind.

## Content already in the current record
- 3189 of 3307 files match by sha256 somewhere in the current record (journal 10-07..10-16, evidence 10-08..10-16, 220+ knowledge files, tools, targets, decisions-adjacent files).
- decisions.md (68,716 B): not a sha match (current is longer) but 353 of 353 non-blank lines exist in agents/state/decisions.md. Nothing unique.
- journal/2026-10-17.md, tools/README.md: 0 unique lines. Everything below is edited-copy-or-absent.

## Unique content (118 non-sha-matches; 75 are evidence)
Worth keeping:
- evidence, 75 files, 1,058,584 B total, paths missing from agents/evidence/ (current dirs hold renamed or fewer files). Cited by current files: ts-contract.md, rust-yeti-sdk*.branch.txt, rust-cell-route*.branch.txt (cited by evidence/2026-10-20/YTC-2567/review.md), stage3/* (cited by 2026-10-17/ts-reference/stage3/review.md), linodes.json (cited by 2026-10-27/ytc-2735), cloudflare-dns-records.json (journal 2026-10-27). Groups: 2026-10-16/ts-reference/surface-r6/r7/r8.md (110-119 KB each) and an edited surface.md (120,891 B); 2026-10-17/ts-reference/stage3/ (43 files: red.md, results.md, gen_stage3.py, mutate.py, s1/, red/, green/, mutations/ logs); 2026-10-20/YTC-2567/ (24 files, .r1/.r2 reds and greens, *.branch.txt up to 50 KB, ts-contract.md 13,600 B); 2026-10-27/{fleet-record/cloudflare-dns-records.json 8,333 B, linode-inventory/ 3 files}. Keep: finding-evidence others cite.
- findings.md (6,927 B): one entry absent from state/findings.md, "2026-10-26 The gate worktree runs rustdoc 10-16x slower than a lane" (open, YTC-2728, cites evidence/2026-10-26/doc-warm). Present only as journal/2026-10-26.md echoes. Keep (finding); fold into state/findings.md.
- knowledge/self-host-runbook-draft.md (22,580 B): first draft, never run, install of a Yeti cluster on customer servers (2026-10-05). No counterpart anywhere in the current record (301/310 lines unique); decisions.md names "Roles plus self-host runbook" as the deployments first step. Keep (unique deliverable).
Low value, superseded or echoed:
- knowledge/four-ticket-statuses-merged-is-terminal.md (3,359 B): superseded by knowledge/five-ticket-statuses-merged-is-terminal.md (owner ruling 2026-10-28).
- knowledge/linear-board-state-policy.md (4,513 B): echoed in journal/2026-10-28.md and issues-manual.md.
- knowledge/disk-floor-20gb-for-ci-lanes.md (2,345 B): content in decisions.md, journal/2026-10-14.md, knowledge/box-budget.md.
- knowledge/standing-approval-merge-green-lane-prs-into-dev.md (1,752 B): in decisions.md and github-manual.md.
- knowledge/the-demo-runs-dev-and-rolls-after-every-merge.md (1,269 B) and procedures/merge-roll-smoke.md (6,887 B): current copy is knowledge/procedures/merge-roll-smoke.md (28/94 lines differ; edited).
- knowledge/linode-fleet-provision.md (1,750 B), knowledge/subagent-operating-protocol-boilerplate.md (5,578 B): no current copy; facts live in journals. Nothing of value beyond history; keep only if archiving whole.
- knowledge/public-api-gate-mechanics.md: sha-matches agents/evidence/2026-10-28/retired/. Nothing unique.
- state.md (4,087 B), README.md (728 B), workspace.yaml: stale snapshots of agents/state/state.md, AGENTS.md, state/workspace.yaml. Nothing of value.
- ~25 knowledge files and targets/yeti/INTAKE.md (2-8 changed lines of 20-120): older revisions of current files; INTAKE differs on the board statuses (four vs five). Nothing of value.

## References needing a rewrite on archive
- Tracked files outside agents/: 0 citations of `agents/developer`. Code hits for "developer/evidence/..." (tools/gates/not-platform, ci-path-filter, tracked-inputs, yeti-ci census tests) are synthetic fixture strings, not this folder. tools/ci/base-reds.toml:189 cites `evidence-2026-10-15/...` (old symlink names; resolves in the current evidence/2026-10-15). tools/audit/.../vendored.rs only lists "agents" as NOT_COPIES.
- Tracked files under agents/ (outside developer/): 1, agents/knowledge/start-here-manual.md:30 ("`agents/developer/` at the repo root is yeti's working record").
- Untracked current record, will read stale: archive/path-moves.md (23 hits, intentional history), journal/2026-10-16.md (6), journal/2026-10-28.md (4), state/decisions.md (5), state/workspace.yaml (1), archive/MIGRATION.md (1), knowledge/start-here-manual.md (1, the tracked one above); 1,962 evidence files cite agents/developer (1,759 in evidence/2026-10-28, 107 in 2026-10-27). Evidence and journals are written history; leave as is (path-moves.md says so).
- Inside developer/: its own state.md, README, tools/, knowledge/ cite agents/developer paths; they move with it.
