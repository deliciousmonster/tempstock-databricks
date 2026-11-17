# Targets

The record of each other repository worked from this folder, one folder each, named for the
repository in lower case (`targets/<name>/`). The repository's checkout lives elsewhere
(`~/Developer/repositories/<org>/<repo>`); only the crew's record of it lives here.

- `AGENTS.md`: the target's current state, its folders, where its code is, the crew's role there,
  its author table and never-list with sources; under about 8 KB.
- `INTAKE.md`: upstream's answers to the intake sheet, each with its source, and the answers to the
  pull-request questions once asked.
- `UPSTREAM-PRACTICE.md` and `upstream-practice.json`: how upstream builds and tests a change, and
  the JSON the placement gate reads.
- `check.mjs`: the target's checker, which fetches upstream and reports drift for every cited line.
- `state/`: machine-written state (catalog, checker output); git-ignored by the target's own
  `.gitignore`.
- `<slug>/`: one issue or product change: its `AGENTS.md` (current state), `plan.md`, `issue.md`,
  `journal/`, and the drafts that leave the machine.
- `journal/`, `evidence/`: as at the top of the workspace, for this target alone.
