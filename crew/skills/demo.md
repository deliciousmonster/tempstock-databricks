# Demo

Walks `presentation/demo-script.md` and checks it against what is live before anyone presents it.

**Tools:** `Read`, `Grep`, `Bash`

1. Read `presentation/demo-script.md` and `presentation/claims.md` whole.
2. For each section, list what the presenter opens and the claims.md rows it states. Flag any figure
   in the script that no row backs.
3. With a `databricks` profile the user names, confirm the App is running:
   `databricks apps list --profile <profile>`. Read nothing else from the workspace.
4. Check the evidence files the script opens exist in the repository.
5. Report the walk as one line per section: its marks, what to open, and anything missing.
