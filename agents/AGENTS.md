# Developer crew workspace

The developer crew's record for the folder this one sits in: what it knows, has decided and has done
here, as markdown. Any agent that opens it starts here, then reads `state/state.md` and the newest
file in `journal/`. It travels with the folder and is versioned however the folder is
(`state/workspace.yaml`, vcs). The crew's general knowledge stays in the crew repository and is never
copied in. Each folder below carries a README saying what goes in it.

<!-- map: the crew's config/layout.yaml; rewritten by developer workspace init -->
- `history.md`: What the crew did, by stage, and where the retired record lives.
- `state/state.md`: The working directory's current truth and status table, under about 8 KB; the SessionStart hook prints it.
- `state/workspace.yaml`: The account the crew acts as here, and how the folder's changes are kept: vcs kind, commit and push.
- `state/decisions.md`: The owner's dated rulings for this folder, under Owner decisions of <date> headings.
- `state/findings.md`: Defects found here, filed or not, with their evidence paths.
- `journal/`: The dated history, appended and never rewritten.
- `knowledge/`: Durable facts about this folder, one file each.
- `evidence/<date>/`: Raw output, logs and pages read, one folder a day.
- `tools/`: Scripts the crew wrote for this folder's work and keeps using.
- `targets/<target>/AGENTS.md`: Another repository's current state, its folders, where its code is, and its journal.
- `targets/<target>/INTAKE.md`: Upstream's answers to the intake sheet, each with its source.
- `targets/<target>/<slug>/AGENTS.md`: One issue's or product change's current state, in about 8 KB.
- `targets/<target>/UPSTREAM-PRACTICE.md`: How upstream builds and tests a change, with the JSON the placement gate reads.
- `archive/`: Retired copies, and each migration's list of moves: path-moves.md maps an old path to its new one.
<!-- /map -->
