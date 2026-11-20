# SDLC deliverables for crewkit: a design proposal

Status: proposal for the owner's approval, written 2026-11-20. Nothing here has been built, run or changed. Every claim about a repository was read from its files; where I did not read a file, the text says so.

crewkit should own six things and no crew should restate them: five deliverables (`brief.md`, `interview.md`, `requirements.md`, `design/`, `development.md`), a gate record on each, and one command, `crewkit sdlc`, that reports the stage, names the next gate and lints the set. The crews keep their roles, tasks and crew-specific files and call crewkit for the rest. The release is 0.17.0.

## 1. The deliverable set

### 1.1 What a deliverable is, and where it lives

A project is what the owner wants delivered. It is not a repository: one target can host several projects, and one project can span targets (the weather-signal demo works in its own repository and in crewkit). So the set is keyed by project, not by target.

- One project in a workspace: the five deliverables sit at the workspace root, `agents/brief.md`, `agents/interview.md`, `agents/requirements.md`, `agents/design/`, `agents/development.md`. The databricks and workato workspaces already keep `brief.md` there.
- Several projects: each gets `agents/projects/<slug>/` holding the same five. The root project, if there is one, is the workspace's standing mission.
- `crewkit sdlc` finds a project wherever a `brief.md` sits at the workspace root or in `projects/*/`. It reads nothing else, never `evidence/`, and so costs the same in a 35,000-file folder as in a 40-file one.
- Units of work stay where they are. A developercrew slug (one worktree, one change) keeps `targets/<target>/products/<slug>/` and is a row in `development.md`, not a project.

Profiles. `profile: full` is the default. `profile: light` lets `design/` be `index.md` and `feedback.md` alone, with no component docs. Employment and Mareas use light.

### 1.2 Templates and minimal headings

crewkit ships the templates in `src/crewkit/templates/sdlc/` as package data. They are public, so they carry no owner data. A document's front matter holds its status and the gate record; there is no separate state file.

`brief.md`. The owner's narrative, a human description. Bullets are for informal requirements only.

    ---
    status: draft | ready
    shared_with:            # optional: a path to the identical copy, checked by lint
    ---
    # Brief: <name>
    ## What we want to deliver
    ## Who it is for and why
    ## Informal requirements      (bullets)
    ## Sources                    (data, systems, links)
    ## Outputs                    (formats and where they land)
    ## Constraints and out of scope

No question and answer, no status, no history in the brief. Those have homes below.

`interview.md`. The agent's questions and the owner's answers, one entry each, so a resumed session asks only what is open.

    ---
    status: open | complete
    brief_hash: <sha256 of the brief when last interviewed>
    ---
    # Interview
    ### Q-001 <topic>
    - Asked: <date> by <role>
    - Question:
    - Options: (recommended first, per the owner's survey rule)
    - Proposed: <the agent's draft answer, marked unverified>   (optional)
    - Answer: <the owner's words, quoted>
    - Answered: <date>
    - State: open | answered | deferred | withdrawn
    - Feeds: REQ-003, REQ-004

`requirements.md`. Sufficient for the owner to sign or amend.

    ---
    status: draft | in-review | approved | amended
    rev: 1
    ---
    # Requirements
    ## Summary
    ## Requirements
    ### REQ-001 <title>
    - Statement:
    - Source: brief section, Q-003, owner words with date, or `assumed` (agent's inference)
    - Priority: must | should | could
    - Success: the measurable criterion
    - Acceptance: the test, command or manual check, and the result that passes
    - Applies: all | <variant>       (optional; for shared requirements)
    ## Out of scope
    ## Assumptions and open items
    ## Changes
    ## Sign-off

`design/`. A folder, so the owner reviews it as a set.

- `index.md`, front matter `status` and `requirements_rev`. Headings: Components (a table: component, doc, serves REQ ids), How they interact, Data contracts, Infrastructure, Order of development, Success criteria (REQ to how it is verified, and where the tests live), Example functions (signatures and one call), Folder structure, Sign-off. A heading may say "none, because ..."; it may not be missing.
- `<component>.md`, one per component: Serves (REQ ids), Interface, Failure semantics, Notes. Optional `contracts.md` and `infrastructure.md` when `index.md` would outgrow a page.
- `feedback.md`: one `## Round N (date)` per review, with `### FB-001 <summary>` entries, each with From (owner, a reviewer role, a maintainer proxy), Concerns (the doc), Disposition (open, accepted, rejected with reason, deferred) and Resolved in.

`development.md`.

    ---
    status: planned | active | blocked | accepted
    tracker: none | linear | jira
    tracker_project:
    tracker_source: file | board     # which copy is authoritative
    synced:                          # when the mirror was last reconciled
    ---
    # Development
    ## Order                (waves, from the design's order of development)
    ## Tasks               | ID | Task | Serves | Role | Status | Slug or branch | Ticket | Evidence |
    ## Acceptance          | REQ | Check run | Result | Evidence |
    ## Blocked and dropped  (each with its reason)
    ## Sign-off

Task status is `todo`, `doing`, `blocked`, `review`, `done` or `dropped`. Task IDs are `TASK-001`. Evidence is a path under `evidence/`.

### 1.3 Stages and gates

The stage is computed from the files. Nothing stores it, so nothing can disagree with it.

    brief ──content──> interview ──no open Q, status complete──> requirements(draft)
      ──[G1 owner approves requirements]──> design(draft)
      ──[G2 owner approves design]──────────> development
      ──all tasks done or dropped, every must REQ has a passing Acceptance row──> acceptance
      ──[G3 owner accepts delivery]─────────> done

Three hard gates, all the owner's. The directive asks for a sign-off on requirements and a review of the design; I add the third because "done" needs a person to say it, and the Lead's rerun of the gate is the evidence for it, not the decision. Interview completion is the agent's declaration, checked by lint (no `open` question); the owner confirms it by approving the requirements built from it.

How approval is recorded. A `## Sign-off` table in the document being approved:

    | Rev | Date | Approver | Kind | Words | Hash |
    | 1 | 2026-11-21 | owner | approved | "yes, build it" | 9f2c... |

- Words are the owner's own, quoted, and may not be empty. Kind is `approved` or `adopted` (see section 5).
- The hash is sha256 of the normalized `## Requirements` section for G1, of every `design/*.md` except `feedback.md` for G2, and of the `## Tasks` and `## Acceptance` tables for G3.
- Lint recomputes the hash. A requirement edited after sign-off without an approved change request is an error.
- `crewkit sdlc approve <gate> --by <name> --words "<quote>"` writes the row. crewkit cannot tell an owner's word from an agent's claim. The control is the crew's own: the command is held by the Lead alone (a guard rule on subagents), and the Lead runs it only after an AskUserQuestion answer. The hash makes a silent edit visible; it does not make a forged approval impossible.
- `approve requirements` refuses while any `must` requirement lacks Success or Acceptance, and while any requirement's Source is `assumed` and not listed under Assumptions for the owner to see.
- The approver defaults to the owner. A deployment engagement's per-change customer sign-off is a customer approval relayed by the owner, recorded as `Approver: customer (via owner)`. An agent never speaks to a customer.

Change after sign-off. A change request is a `### CR-001` entry under `## Changes`: what, why, requested by, affects (REQ ids), status `proposed | approved | rejected`. The owner approves a CR with one command; it adds a Sign-off row, bumps `rev`, and records the new hash. Design docs carry `requirements_rev`; a doc whose number is below the rev of a requirement it serves is stale until someone re-reads it and updates the number. The owner re-approves only what the CR touched, not the whole set.

Staleness has two other checks. `interview.md`'s `brief_hash` differs from the brief's: the brief changed after the interview, and the agent re-opens the interview for the changed sections. A design doc changed after G2 without a `feedback.md` round: re-approval needed.

### 1.4 How the existing files relate

| File | Verdict | Rule |
|---|---|---|
| `state/state.md` | stays, shorter | Current truth only: what runs now, loops, next. `## Now` names work by TASK id and carries no status words. Its status table goes; task status lives in `development.md` alone. |
| `state/decisions.md` | stays | The owner's operating rulings: account, vcs, merge policy, standing rules, anything that is not a requirement. A ruling that settles a requirement is recorded once, in `interview.md` before sign-off and as a CR after. When a ruling must live in both, `decisions.md` holds a one-line pointer to the Q or CR, never a second copy of the words. |
| `state/findings.md` | stays | Defects. A finding that needs work becomes a task citing it. |
| `journal/` | stays | Dated history, append only. Gate events are not copied there; the Sign-off table is the record. |
| `evidence/<date>/` | stays | Raw output. Acceptance evidence and the pages read for an interview land here and are cited by path. |
| `knowledge/` | stays | Durable facts. Design cites them; it does not repeat them. |
| `PLAN.md`, `plan-<date>.md` (any level) | absorbed | Into `design/` and `development.md`. Retired to `archive/pre-sdlc/`. |
| The Q and A table, the "what the crew did" narrative and the "where it stands" section of a hybrid `brief.md` | absorbed | Q and A into `interview.md`; where it stands is `state.md`; the crew narrative goes to `archive/` or the presentation, not the brief. |
| `history.md` (databricks) | stays for now | A narrative of the build by stage; it is not a deliverable. Owner decision 9. |

## 2. Improvements

In scope for 0.17.0, each cheap because it is a check on files crewkit already reads:

1. **Traceability IDs.** `REQ-n`, `Q-n`, `CR-n`, `FB-n`, `TASK-n`. Lint checks that every task and design doc cites a REQ that exists, and that every `must` REQ is cited by a design doc and a task. Test linkage is one more column: a task or design row names the test path, and `--tests <dir>` greps that tree for `REQ-n` in a later release.
2. **Success and acceptance on every requirement.** A requirement without them cannot be built or verified; the template makes the two fields part of the entry and the approval refuses `must` entries without them.
3. **Change-request path** and **hash sign-off** (section 1.3). Without them, "approved" is a word and a later edit rewrites what was agreed.
4. **Staleness** by `requirements_rev` and `brief_hash`.
5. **`assumed` as a source.** Agents decide things under a vague instruction. Mareas shows it: "dramatically simplify" became six simplifications chosen by the Lead. They are legitimate drafts and need the owner's eye, so they are marked and surfaced.
6. **A proposed answer on each question.** The agent drafts from the brief and its sources; the owner confirms or corrects. The interview gets shorter, and the answer is still the owner's, quoted.
7. **Drift check for shared copies.** `shared_with:` in the brief's front matter; lint compares hashes when the other file exists. It exists for tempstock, where two repositories carry one brief.
8. **Profiles** (`light`) so a job search and a school website are not forced through component docs.

Out of this release, listed so nobody assumes them: a Linear or Jira client inside crewkit (the Clerk already writes to the board through MCP; crewkit defines only the file contract); running acceptance checks; an HTML report; employment's Record flow reusing the sign-off writer (it has its own approve step today, and sharing the mechanics is a follow-up); moving the near-identical `journal/`, `evidence/`, `archive/` and `decisions.md` template text out of both crews into a crewkit base template. I saw the same file names in both crews' `templates/workspace/` and did not diff them.

## 3. crewkit changes

crewkit today (read: `src/crewkit/workspace.py` at 88 lines, `migrate.py` at 375, README, CHANGELOG; v0.16.2, core depends on `pyyaml` only, Python 3.11 or newer). A crew passes its own `templates/workspace/` to `workspace.init`; crewkit ships none. `migrate.plan` and `apply` relocate or lift a record and commit nothing. The change keeps both properties.

**Templates.** `src/crewkit/templates/sdlc/`: `brief.md`, `interview.md`, `requirements.md`, `design/index.md`, `design/feedback.md`, `development.md`, plus `GUIDE.md`, the process in one page. Crews print the guide (`crewkit sdlc guide`) and cite it; neither crew's skill restates the process.

**Library, `crewkit.sdlc`** (stdlib and `pyyaml`; headings and IDs by regex; estimated 300 to 400 lines, not measured):

    STAGES = ("brief", "interview", "requirements", "design", "development", "acceptance", "done")
    projects(ws) -> list[Path]
    status(project) -> Status            # stage, gates, next, problems
    next_gate(project) -> str            # one sentence: what is missing and who acts
    lint(project) -> list[Finding]       # Finding(level, code, path, message)
    scaffold(project, profile="full") -> list[str]     # never overwrites
    approve(project, gate, by, words, kind="approved") -> Path
    change(project, title, affects) -> str             # appends a CR draft, returns its id
    retire(ws, paths) -> list[str]       # move to archive/pre-sdlc/, rewrite references, log in path-moves.md
    line(ws) -> str                      # one line for the SessionStart hook

**CLI.** `crewkit sdlc status | next | lint [--strict] [--json] | init | approve | change | retire | guide`, run beside the existing `crewkit install | doctor | update | lint`. Each crew's console script adds `<crew> sdlc ...` through `crewkit.commands.dispatch`, one table line per crew. Exit 0 clean, 1 findings, 2 usage.

**Lint rules.** Errors: a deliverable missing for the current stage; a required heading missing; an unknown status; a later deliverable approved while an earlier one is not; a sign-off with no words or a hash that no longer matches; a duplicate ID; a task or design doc citing a REQ that does not exist. Warnings: a REQ with no Success or Acceptance; a REQ cited by no design doc or no task; a design doc stale against `requirements_rev`; a `done` task whose evidence path does not exist; open `FB` items while the design is approved; a `tracker` set and a task with no ticket; a `shared_with` copy whose hash differs.

**Workspace and migration.**
- `workspace.init(..., sdlc=True)` writes the SDLC templates beside the crew's, never over them.
- `Layout` gains `sdlc: bool = True` and `sdlc_sources: dict[str, str]` (a path pattern to the deliverable it feeds). `migrate.plan` then adds a `scaffold` step for each missing deliverable, and prints each source as a review line ("`targets/weather-signal/PLAN.md`: draft source for `design/index.md`"). It moves no content, because splitting a hybrid `brief.md` is a judgment, and it writes no sign-off.
- `crewkit sdlc retire <path>` is the explicit second step, once the new documents are drafted: it moves the legacy file to `archive/pre-sdlc/` with the existing move machinery, rewrites references outside `journal/`, `evidence/` and `archive/` as `migrate` already does for lifted records, and appends to `archive/path-moves.md`.
- A rerun with every deliverable present plans nothing, as the existing marker rule does.

**Tests.** `tests/test_sdlc.py`, on synthetic workspaces built in a temp directory: one fixture per stage, checking `status` and `next_gate`; each lint code with a minimal failing file; `approve` then an edit then lint (hash mismatch); a CR raising `rev` and staling a design doc; `light` against `full`; `shared_with` drift. Extend `tests/test_workspace.py` so `init(sdlc=True)` writes the six files and overwrites none. Add a migrate case with a legacy `PLAN.md` and a hybrid `brief.md` asserting scaffold only, then `retire`, then a clean rerun. Add one case with a 30,000-file `evidence/` and assert `status` and `lint` open only the deliverables. `tests/test_readme.py` already runs the README's quickstart; add the `sdlc init` and `status` lines to it. I did not read the existing migrate tests; the new ones should sit beside them in whatever file holds them.

**Release.** Version 0.17.0, because the public API grows and no name changes. CHANGELOG entry in the file's format with a "Consumers" line: a pin and lock change; a crew that passes `sdlc=False` is untouched. README gains a `crewkit.sdlc` row in the module table and a short section. Annotated tag `v0.17.0`, pushed with `scripts/push.sh`.

## 4. developercrew and employmentcrew

Decision rule: the crews keep roles, tasks, knowledge and crew-specific files; crewkit owns the deliverable set, the gates and the status. A crew's skill says "run `<crew> sdlc status` and follow its next gate" and nothing more about the process.

### 4.1 developercrew

Artifacts it writes today, and what each becomes (read from its SKILL, modes, templates, `layout.yaml`, `tasks.yaml` entries for intake, design, framing, parity, docs and ticket tasks, `playbook.md`, `products.md`):

| Artifact today | Stage it belongs to | Verdict |
|---|---|---|
| `apm/PLAN-<date>.md`-form plan from `product_intake` | brief, interview, requirements | Absorbed. The task keeps its name (a heading other files cite is renamed only with every citation) and changes its output: interview entries and a requirements draft. The Scout's reading of upstream issues, docs and APIs is kept as the evidence for the interview. |
| `PLAN.md` at a workspace or target level | requirements and design | Absorbed into `requirements.md`, `design/` and `development.md`; retired. |
| `<target>/INTAKE.md` (upstream's answers to the intake sheet) | none | Stays. It is a dossier on the target, not the owner's requirements. The guide says so, since "intake" now sounds like gathering. |
| `UPSTREAM-PRACTICE.md`, `upstream-practice.json` | design input | Stay. Design cites them. |
| `<slug>/context.md` (the Cartographer's brief) | design input | Stays. A design component cites it. |
| `<slug>/plan.md` (invariant, failure-semantics rows, test table, design note) | development, per slug | Stays as the change-level plan. It cites its `design/<component>.md` and REQ ids and does not restate either. The line is: `design/` says what the components are and how they meet, owner-reviewed; `plan.md` says how one change is made safe, engineer-reviewed. |
| `<slug>/framing.md`, the Maintainer's verdict | design review | Stays. Its verdict is also one `FB` entry in `design/feedback.md`, with a link; `check.json`'s `designVerdict` stays as the checker's copy and the same task writes both. |
| `<slug>/parity.md`, `release_gates` output, soak evidence | acceptance | Stay. They are cited as the Evidence of an Acceptance row. |
| `<slug>/AGENTS.md` (lane state) | development | Stays; status words come from `development.md`. |
| Tickets (Linear via the Clerk) | development | Mirror of `development.md` rows, or the authority when `tracker_source: board`. |
| `change-<n>.md`, `handover.md`, runbook (deployments track) | design and development | The engagement is a project: `customer_intake` feeds the interview, `runbook_draft` and `change_plan` feed `design/`, each change is a task, and `customer_signoff` is a customer approval relayed by the owner. Files stay. |
| `issue.md`, `check.json`, the issue folder (issue track) | none | Outside the SDLC. A filed issue is its own deliverable with its own bar. |
| `state/state.md` status table | development | Removed from the template; `## Now` cites TASK ids. |

Duplications found, each to be removed:

1. `product_intake`'s dated plan against interview and requirements. Same content, two homes.
2. `PLAN.md` against `design/` and `development.md`; workato has one at the workspace root, databricks one under a target.
3. The product track's gate "code starts on a framing verdict of sound or the owner's word" against G2. They merge: `build_change` requires the project's design approved and the slug's framing sound or the owner's recorded word. The existing rule stays as the per-slug half.
4. `check.json.designVerdict` against `feedback.md`. Written by one task; named in the guide as a mirror.
5. `state/state.md`'s status table against `development.md`.
6. The Lead's `pursue-goal` step 1, "turn the goal into a checklist, put unclear items to the owner as a survey," against brief, interview and requirements. The mode keeps its exercise steps and starts from the approved requirements.
7. The workspace map. Each crew's `layout.yaml` describes its files and renders them into `AGENTS.md` and `INDEX.md`. crewkit exports `SDLC_MAP`, and the crew merges it instead of retyping five entries.
8. Process text. Both crews' skills describe resolve, init and migrate; the SDLC paragraph is written once, in `GUIDE.md`.

What developercrew changes, concretely:

- `layout.yaml`: add `brief`, `interview`, `requirements`, `design`, `development` to `paths`; merge `SDLC_MAP` into `map`; call `workspace.init(..., sdlc=True)` and pass `sdlc_sources` (`**/PLAN.md`, `**/plan-*.md`) to `Layout`.
- `tasks.yaml`, by section: `intake` adds "for a goal or product, draft `brief.md` from the answers"; `product_intake` as above; `design` expected output cites `design/<component>.md`; `framing_review` appends a round to `design/feedback.md`; `file_ticket` and `update_ticket_or_pr` add "mirror `development.md` rows when `tracker` is set". Three new tasks: `draft_requirements` (Lead, deep), `solution_design` (Lead with the Cartographer's `context_brief`, deep) and `plan_development` (Lead, deep). The Lead runs the interview itself, since every owner question is the Lead's.
- `crew.yaml`: one standing rule, "the stage comes from `developer sdlc status`; do not start a task past the next gate." The SessionStart hook prints `crewkit.sdlc.line` after `state.md`.
- `tools.yaml`: a capability `sdlc-approve`, held by the Lead only, with a never-rule for subagents on `Bash(* sdlc approve*)`.
- `modes/`: `setup.md` gains "start the brief" after the workspace exists; `build-product.md` starts at G2; `pursue-goal.md` as in item 6; `survey.md` and `carry-issue.md` untouched.
- `knowledge/playbook.md` and `products.md`: replace the product-intake and "where the work lives" text with a pointer to the guide and the slug-level split above. `developer render` regenerates `INDEX.md` and the agents.
- Pin crewkit to `v0.17.0`, bump the version, run the crew's own tests, `developer render run --check` and the python gates, commit as the crew repository's own account and push with its script (the standing exception for the crew's own repository).

### 4.2 employmentcrew

Its workspace is a person's job search. Read: `SKILL.md`, `templates/workspace/`, `layout.yaml`'s map, the flow list, `flows/interview.md`, headings of `record.md` and `onboard.md`. I did not read the bodies of the other flows.

| Artifact today | Verdict |
|---|---|
| `facts/facts.yaml`, `record/`, `profile/`, `resumes/base/`, `letters/`, `voice/voice.md` | The career record. Crew-specific products of the work, not SDLC documents. Stay. |
| `interviews/<date>.md`, the `interview` flow | Career-fact interviews for the bank. Stay, and are not `interview.md`. The guide names the difference, and the word is overloaded enough that I would leave both names alone and say so once. |
| `state/targets.yaml` | The machine-read half of the search's requirements. Stays as the data contract and the only place its values live. |
| `applications/` (`log.json`, `status.md`, `scout/`, one folder per posting) | Per-application work, tracked by its own log. Not mirrored into `development.md`. |
| `state/state.md` area and status table | Removed; the table's rows become `development.md` tasks. |
| `state/outreach.yaml`, `scout-runs.yaml` | Stay, machine state. |
| `Onboard` flow | Becomes the first interview: it writes `brief.md` from the owner's resume and goal and its questions go into `interview.md`. |
| `Record` flow's "approve" step | Stays. It is the one place the crew already has an interview, a unify and a sign-off; it keeps its own mechanics until the shared sign-off writer is reused (a follow-up). |

How the set maps for a search (profile `light`): `brief.md` is the person's target role, why, deadlines and constraints; `interview.md` is the requirements interview (scope, geography, pay, knockouts, volume); `requirements.md` has REQs with success criteria such as applications a week and the response rate that would count as working, and cites `targets.yaml` keys without restating their values; `design/index.md` records which sources and flows run and which base resumes exist, pointing at the crew's flows; `development.md` holds the setup tasks (onboard, record approved, base resumes built, LinkedIn synced, first scout) and the standing loops.

Duplications found: the state table against `development.md`; the requirement text against `targets.yaml` values (the rule above); the word "interview" for two things; the workspace init, resolve and migrate paragraphs shared with developercrew.

What it deletes: the state-table rows; its init and migrate wiring in favour of crewkit's `sdlc=True`. What it calls: `employmentcrew sdlc status | next | lint | approve`, `workspace.init(sdlc=True)`. `/employ status` adds the one-line stage. The Lead's guard gets the same `sdlc approve` never-rule for subagents. Employment adopts after developercrew, on the owner's own folder, since a job search has no code gate to prove the design first.

## 5. The four workspaces

All four are in the standard layout: `AGENTS.md` and `CLAUDE.md` at the root, `state/`, `journal/`, `knowledge/`, `evidence/`, `targets/`, `tools/`, `archive/`. None has `requirements.md`, `design/`, `development.md` or `interview.md`. Two have a `brief.md`. All existing work is being adopted after the fact, so the sign-off for each is `Kind: adopted`: the owner reads the reconstructed document and says it describes what was built. Where I could, I note what the folders hold and what is missing.

### 5.1 Databricks, `/Users/jrepp/Developer/tempstock/databricks/agents`

Git repository, branch `main`, 146 tracked files under `agents/`, 479 under `targets/`, 244 in `evidence/`. `state/state.md` is 5 KB.

| Today | Becomes | Edit |
|---|---|---|
| `brief.md`, 22 KB, a hybrid. "The mission now" appears twice (lines 8 and 52, the second without "The"), then the request, 27 questions and answers, the owner's typed words, what the crew did, mechanical recreation, where it stands. | `brief.md` replaced by the shared brief; the rest redistributed | See 5.5. |
| The questions table and "what the owner typed beyond the surveys" | `interview.md` | One `Q-` entry per row, answers verbatim, `Recommended` kept. Exists. |
| "Mechanical recreation (owner, 2026-11-18)" and "Teardown and the acceptance test" | requirements (must) | `REQ` with Acceptance: `weather-signal bootstrap` then the proof tool; evidence `evidence/2026-11-19/proof-2`. Exists, needs rewording as a requirement. |
| "What the crew did", "What crewkit carried", "Where the owner's knowledge changed the course" | `archive/` or the presentation | Not a brief. |
| `targets/weather-signal/PLAN.md`, 20 KB, "still a proposal" dated 2026-11-17 | `design/index.md` and component docs | Superseded in parts by later rulings; the draft must apply `decisions.md` before it is trusted. Retire after drafting. |
| 17 slug folders under `targets/weather-signal/products/` and 3 under `targets/crewkit/products/` | rows in `development.md` | One task per slug, status read from `state.md` and `history.md`. The per-slug docs stay. The slug docs are named `design.md` (6), `plan.md` (5) and `spec.md` (1); lint does not care, and I would not rename them. No `framing.md` or `parity.md` is left in them, and `history.md` says the record was curated, so the framing and parity verdicts are missing. |
| `state/state.md` Goal and Product bullets | requirements summary | Kept short in `state.md`, with a pointer. |
| `state/decisions.md`, 44 KB | stays | Requirements cite its date headings as Source. Not split. |
| `history.md`, 4.5 KB | stays for now | Owner decision 9. |
| Success criteria | missing as a set | Partly present: `presentation/claims.md` (measured claims), the proof PASS and the suite counts. Needs a pass to turn each must requirement into Success and Acceptance. |
| `development.md`, `design/feedback.md` | missing | The per-slug review files (`review-break-rN.md`, `review-build-rN.md`) are the feedback in all but name; the new `feedback.md` summarizes them and links, and does not copy them. |

Risks. The repository is the product's, so `agents/` edits go through `main`, and lanes branch from and merge into `main` (memory: `main` is the only branch). Do the move between lanes, in one commit, with no lane touching `agents/`. The worktree this study was launched in vanished while I worked; I did not investigate why. The shared brief and the Workato copy must stay identical: see 5.5.

### 5.2 Workato, `/Users/jrepp/Developer/tempstock/workato/agents`

Git repository with its own remote, `deliciousmonster/tempstock-workato`. **A live session owns it.** `state/state.md` was written at 10:56 and the last commit is `b4e3727` at 10:56 today; its `Now` list shows phase 2 lanes running (ops-integrity, cli-hardening, steps-correctness, dashboard-fixes), with worktrees under `.worktrees/`, and untracked files are appearing under `evidence/2026-11-20/`. I have written nothing there and propose that nobody does but its Lead.

Proposed handover: the databricks Lead sends the Workato Lead a message (the `peer-sessions` capability) with the approved templates, the shared brief and this table, and asks it to schedule the move between lanes. The owner decides whether it moves now or after phase 2.

| Today | Becomes | Edit |
|---|---|---|
| `brief.md`, 22 KB: the Workato directive quoted, "the mission now", then a copy of the Databricks brief of 2026-11-18 | replaced by the shared brief | The directive moves into the shared brief's Workato section. The copied Databricks Q and A are the other session's questions; they do not go into Workato's `interview.md`. |
| Workato's own questions | `interview.md` | Missing. I found the rulings in `state/decisions.md` (12.6 KB) and `PLAN.md`'s "Owner decisions, 2026-11-18" but did not find the question text. Reconstruct from `decisions.md` and `journal/2026-11-18.md`, each entry marked `Reconstructed`. |
| `PLAN.md` at the workspace root, 11 KB, with dated supersessions at its end | `design/index.md` and `development.md` | Its "Stages and exits" becomes the Order; "Platform mapping" and "Tables" and "Recipes" become component docs. Read the dated sections last, since they supersede the early text. |
| `knowledge/weather-signal-spec.md` | `design/spec.md` | A spec is design, not a durable fact. It is cited by `PLAN.md` and `state.md`, so `retire` rewrites the references. |
| `knowledge/shared-paths.md` | stays, checked | Likely overlaps the brief's shared data contract. Not compared. One of the two must cite the other. |
| `knowledge/workato-api.md`, `workato-package-shape.md` | stay | Durable facts that design cites. |
| `state/state.md`, 14.5 KB | trimmed | Over the 8 KB the crew's own rule sets. The Goal and `Now` blocks hold requirement and task text that moves to `requirements.md` and `development.md`. |
| `development.md` | missing | Tasks are the lanes in `Now`; lane names and results are in `state.md`. |

### 5.3 Mareas, `/Users/jrepp/Google Drive/Business/Mareas/agents`

On Google Drive, no git (`workspace.yaml` records `vcs: drive`). 212 files under `evidence/`, 6 journal files, `state.md` 5.2 KB.

| Today | Becomes | Edit |
|---|---|---|
| No `brief.md`. The opening paragraph of `state/state.md`: a Google Sites rebuild of the school's WordPress site; the owner on 2026-11-10: match appearance, pages and content including images, but "dramatically simplify", "extremely simple". | `brief.md` | Draft from it and the journal of 2026-11-10; the owner's quotes stay quotes. Exists in fragments. |
| "Source inventory" in `state.md`, and `evidence/2026-11-10/source/` | requirements and evidence | The inventory (pages, 40 images, palette, fonts, navigation) is the checklist for REQs such as "every page's text and images present". |
| "Simplifications (decided by the Lead under the owner's 'extremely simple')" | requirements, `Source: assumed` | Six decisions the owner has not signed. The three forms becoming mailto links and the staff pages folding into Educators are the ones to put to him first. |
| "Site (Chrome ...)" block in `state.md` | stays | Current truth: the live URL, the editor, the DNS rules. |
| `knowledge/` (4 facts), `decisions.md` (4.7 KB: 2026-11-10 hosting, 2026-11-13) | stay | Source for the interview reconstruction. |
| `interview.md`, `design/` (a site map and page structure), `development.md` (page by page, what is live and what is open) | missing | Light profile. An open item the files already name: a Google Form for admissions is "an open choice for the owner". |

Risks. A Drive folder has no undo and no history beyond Drive's own version list; a rename pair syncs as a delete and a create and can leave "(1)" copies if another device is writing. The migration here is scaffold only, five new files and no moves, which a sync handles. Copy the folder out of Drive first, as a backup, and ask the owner whether anyone else (a board member, the school) has the folder open. Sign-off hashes live in Drive-synced text with no commit to prove the date, so the date and the quoted words carry the record. The deliverable is a live site on the school's Workspace account, not a repository, so Acceptance rows are checks in Chrome and the Evidence column holds screenshots.

### 5.4 Yeti, `/Users/jrepp/Developer/yeti/agents`

Git repository, branch `main`, working tree clean at the time I looked. 35,066 files and 1.8 GB on disk under `agents/`; 3,376 tracked; 31,376 in `evidence/` alone. `knowledge/` holds 265 entries at its root with an `INDEX.md`. The product's work runs as Linear tickets (`YTC-n`) and lanes in `.claude/worktrees/`; `docs/adr/` has 46 records, and `docs/` keeps only `adr/`, `business/` and `README.md` by the operator's ruling of 10-29. **A live Lead runs here**, with standing cadences (a status table every 15 minutes) and rules about what may touch the repository.

| Today | Becomes | Edit |
|---|---|---|
| No `brief.md`. The mission is in `state/state.md` ("Who works here": the operator's rulings of 10-27, 10-28, 10-29, 10-30, 11-02, 11-13) and `knowledge/INDEX.md`, with product facts in `docs/business` and `docs/adr`. | `brief.md` | Short: what Yeti is, who the crew works for, and what the owner wants delivered now, the performance phase. Draft from `state.md`; the owner edits. |
| The operator's standing rulings | `requirements.md` | One REQ each with the date as Source, for the ones that are requirements (no hosted PaaS; beat the comparison by a stated margin; every perf change measured in paired rounds). The rest stay in `decisions.md`. |
| Architecture | `design/index.md` | Links to `docs/adr/`, `STRUCTURE.md` and `CRATES.md`. It points; it does not copy. |
| The board | `development.md`, `tracker: linear`, `tracker_source: board` | The Clerk writes a snapshot, one-way, board to file. Tickets must not link the file: the operator ruled on 10-28 that no code, comment, test, CI line or ticket names `agents/`. |
| `targets/yeti/` | stays | Only `INTAKE.md`; there are no slug folders. |
| `agents/developer/`, 24 entries in the older layout, beside the lifted record | not touched | Present, with `MIGRATION.md`, `evidence-2026-10-*` folders and its own `state.md`. I did not compare it with the lifted record. If `workspace resolve` reports it as `legacy`, a migrate would plan collisions on every file. The owner decides what it is before anything else moves (decision 10). |

Risks. Size: `status` and `lint` read only the deliverables, and `retire` must not rewrite `journal/`, `evidence/` or `archive/`; the 30,000-file test case in section 3 is there for this. A move that rewrites references across `knowledge/` and `state/` touches tracked files the Lead is reading; do it in one commit, with the Lead told. A migrate planning over the whole of `agents/` was never designed for 35,000 files and I have not run one; scaffold-only avoids the question. Yeti's `state.md` size and the `agents/developer/` status are the two facts I did not measure.

### 5.5 The shared brief

The draft is `/private/tmp/claude-502/-Users-jrepp-Developer-tempstock-databricks/e140b65a-22b2-4f90-8347-4830defab960/scratchpad/shared-brief.md`, 40 KB by section: Purpose 1.3, The request 3.0, The questions and the answers 6.1 (with the owner's typed words), The owner's rulings to date 10.6, The shared data contract 3.5, Parity 2.3, Databricks 3.9, Workato 4.8, The crew process 2.1, Presentation and delivery 1.0, Where it stands 1.3.

It is a good record and the wrong shape for a brief. Sorting it by the directive:

- Stays in `brief.md`: Purpose, The request, Databricks, Workato, Presentation and delivery, and a short crew process. About 16 KB, still long; the owner may want it shorter.
- To `interview.md`, per workspace: The questions and the answers. Databricks' table is Databricks' interview. The draft's mix of both sessions needs separating.
- To `requirements.md`, identical in both repositories with `Applies:` per REQ: The owner's rulings (each one a REQ with its date as Source, or a pointer to `decisions.md`) and Parity (each parity item a REQ with its acceptance).
- To `design/contracts.md`: The shared data contract. It is a design artifact and is the likeliest place for the two builds to drift.
- Dropped: Where it stands. It is `state.md`'s job and goes stale in a day.

Both repositories carry the identical `brief.md`, and I recommend the identical `requirements.md` too, each with `shared_with:` pointing at the other and lint comparing hashes. Canonical copy: databricks, since the Workato session adopted its mission and copies from it. Neither session edits the other's folder; a change is made in databricks and offered to Workato's Lead.

## 6. Order of work and owner decisions

Order. Each step ends when `crewkit sdlc lint` exits 0 where it applies and the owner has seen the result.

1. The owner approves this design, or amends it, by survey (decisions below).
2. crewkit 0.17.0: templates, `crewkit.sdlc`, CLI, `init` and `migrate` changes, tests, README, CHANGELOG, tag. It is public, so a reviewer reads the templates for owner data first.
3. developercrew: pin, config, tasks, rule, hook, modes, knowledge, render, tests, push.
4. Databricks: dry-run scaffold; draft `brief.md` (from the shared brief), `interview.md`, `requirements.md`, `design/` and `development.md` from the listed sources; the owner reads each and adopts; `retire` the superseded files in one commit between lanes.
5. Message Workato's Lead with the templates, the shared brief and requirements, and its move table. Its Lead moves its own folder.
6. Mareas: copy out of Drive, scaffold, draft from `state.md`, put the `assumed` items to the owner.
7. Yeti: settle `agents/developer/` with the owner, tell the Lead, scaffold, draft the brief and the standing requirements, set up the board snapshot with the Clerk.
8. employmentcrew: pin, `sdlc=True`, state table removal, `/employ status` line, the owner's own folder.

Decisions the owner must make, each with my recommendation:

1. **The set and its places.** Five deliverables at the workspace root for a single project, `projects/<slug>/` for several. (Recommended.) The alternative, a folder per target, ties the set to a repository, which the weather-signal demo already outgrows.
2. **The gates.** The owner approves requirements, design and acceptance; interview completion is the agent's declaration. (Recommended.) The alternative adds an owner gate on the brief, one more stop for a document the owner wrote.
3. **How hard the hash is.** A requirement edited after sign-off without a CR is a lint error; coverage gaps are warnings. (Recommended.)
4. **Sharing `requirements.md` between databricks and workato** as well as the brief, with `Applies:` tags and a hash check. (Recommended.) The alternative lets two files describing one product diverge.
5. **Tracker authority.** The file for databricks, workato, Mareas and employment; the board for yeti, mirrored one-way. (Recommended.) The mirror is the Clerk's work through MCP; crewkit never calls Linear or Jira.
6. **Adoption.** Databricks and workato requirements adopted after the owner reads them; Mareas and yeti reviewed as new, because their requirements are largely inferences. (Recommended.) The alternative, adopting all four as written, signs things nobody confirmed.
7. **Employment's profile and timing.** Light, after developercrew. (Recommended.)
8. **The issue track.** Outside the SDLC. (Recommended.)
9. **`history.md` and the retired narrative** in databricks: keep `history.md` where it is, move the "what the crew did" brief sections into `archive/`. (Recommended.)
10. **Yeti's `agents/developer/`.** The owner says what it is, and whether it goes to `archive/` before anything else moves. No recommendation until someone compares it with the lifted record.
11. **Workato's timing.** Move after its phase 2 lanes land, not during. (Recommended.)
12. **Names.** `INTAKE.md` and the `interviews/` folder keep their names, with the guide saying what each is. (Recommended.) A rename costs every citation.

What this rests on. Read: crewkit's `workspace.py`, `migrate.py` (top and function list), README, CHANGELOG; developercrew's skill, `INDEX.md`, `lead.md`, `layout.yaml`, workspace templates, `playbook.md`, `products.md`, and the tasks named above; employmentcrew's skill, templates and `interview.md`; the four `agents/` trees by listing and sampling the files named; the shared-brief draft by headings and section sizes. Not read: crewkit's tests, most of the Workato and Yeti `state.md` and journals, `shared-paths.md`, the bodies of employment's other flows. Nothing here was run, and every size and count is from `ls`, `wc` and `awk`, on 2026-11-20.

## Corrections from the Workato Lead (2026-11-20, after approval)

- § 5.2: the four phase 2 lanes listed (ops-integrity, cli-hardening, steps-correctness, dashboard-fixes) merged this morning. The live lanes are proof-coldstart (in its scratch proof) and project-lifecycle (queued). "After its current lanes" means after those two and the backend deploy that follows.
- § 5.2: Workato's survey questions exist, quoted with their answers in its agents/state/decisions.md and in full in its session transcript. Its interview.md is built from those; only 2026-11-18 entries with no quote are marked Reconstructed. Workato's Lead moves its own folder once the crewkit tag is sent.
