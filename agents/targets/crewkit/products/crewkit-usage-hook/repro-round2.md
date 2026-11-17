# Round 2 reproduction: R2-M1 (Stop hook in skill frontmatter after --resume)

Reproducer: not the reviewer's probe. Scratch project `/private/tmp/claude-502/-Users-jrepp-Developer-databricks/5c423971-5878-4759-abd9-c73208af1385/scratchpad/r2m1` (own `.claude/skills/probe/SKILL.md`, Stop hook in frontmatter appending to `fired.log`). Claude Code 2.1.326, darwin, measured.

Commands (each: `claude -p <prompt> --model haiku --setting-sources project --strict-mcp-config --mcp-config mcp.json --output-format json`):

| Call | Prompt | Session | fired.log lines after |
|---|---|---|---|
| 1 | `/probe` | 7470515f-536e-4c5f-a7de-4c69650a9b67 | 1 |
| 2 | `Say hello.` with `--resume` of call 1 | same id | 1 (no new line) |
| 3 | `Say bye.` with `--resume` of call 1 | same id | 1 (no new line) |

Result: R2-M1 reproduced. The frontmatter Stop hook fired on the invoking call and on neither resumed call, including a second resume. All three calls exited 0 with empty stderr.

Limits: one skill, one version, Haiku only. Not tested: a resume that re-invokes the skill, or a hook in settings (the non-frontmatter route). 3 Haiku calls used; no PIDs left running; nothing outside the scratch dir and this file was written.

reviewRounds: 2
