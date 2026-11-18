#!/bin/zsh
# Fold the code repository weather-signal/ into this workspace repository, code at the root beside agents/.
# Usage: agents/tools/fold-repo.sh [--rehearsal] [ROOT]   (ROOT defaults to the folder holding agents/)
#
# What it does, in order, after refusing on any precondition below:
#  1. Imports every branch of weather-signal/ except its empty `main`. Each branch B becomes a merge
#     commit whose first parent is this repo's main (agents/ unchanged) and second parent is B's tip,
#     with the code at the root and one merged .gitignore. `git log -- src/` follows the code history.
#  2. Fast-forwards main to the folded `ui`, then commits the record's path fixes on main only.
#  3. Recreates each branch's worktree under ROOT/.worktrees/ (the sibling weather-signal-foundation
#     becomes .worktrees/foundation), copying each old worktree's .databricks/ bundle cache.
#  4. Builds .venv everywhere and .venv-connect at the root and where the old checkout had one.
#  5. Moves weather-signal/ and weather-signal-foundation/ to ROOT/retired/ (repaired, still usable)
#     until the Lead deletes them, scans the new repo's history for secrets, and prints a summary.
# Refuses (exit 3) while PID 55737 or any backfill/history/ingest/archive process is alive, while a
# process holds files under the old checkouts, while any worktree is dirty or lives outside ROOT,
# or while the outer repo is not clean. --rehearsal skips only the process checks, and only off the live ROOT.
# Pushes nothing.
set -euo pipefail
setopt extended_glob null_glob

LIVE=${HOME}/Developer/tempstock/databricks
REHEARSAL=0
if [[ ${1:-} == --rehearsal ]]; then REHEARSAL=1; shift; fi
ROOT=${1:-${0:A:h:h:h}}; ROOT=${ROOT:A}
OLD=$ROOT/weather-signal
FOUND=$ROOT/weather-signal-foundation
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
G() { git -C "$ROOT" "$@"; }
die() { print -u2 "refused: $*"; exit 3; }
say() { print "== $*"; }

# ---------- preflight ----------
[[ -d $ROOT/.git && -d $ROOT/agents ]] || die "$ROOT is not the workspace repo"
[[ -d $OLD/.git ]] || die "no code repo at $OLD"
[[ ! -e $ROOT/.worktrees && ! -e $ROOT/retired ]] || die "$ROOT/.worktrees or $ROOT/retired exists already"
[[ $(G symbolic-ref --short HEAD) == main ]] || die "outer repo is not on main"
[[ -z $(G status --porcelain) ]] || { G status --short; die "outer repo is not clean"; }
for p in databricks.yml pyproject.toml src .claude; do
  [[ ! -e $ROOT/$p ]] || die "$ROOT/$p exists; the root must hold only agents/ and the old checkouts"
done
if (( REHEARSAL )); then
  [[ $ROOT != ${LIVE:A} ]] || die "--rehearsal is for a copy, not $LIVE"
  print "rehearsal: process checks reported, not enforced"
fi

procs=$(pgrep -fl -- 'backfill|history|ingest|archive' 2>/dev/null \
  | grep -E 'weather-signal|tempstock' | grep -v -e "^$$ " -e fold-repo || true)
alive55737=$(kill -0 55737 2>/dev/null && ps -o command= -p 55737 || true)
held=$(lsof -nP 2>/dev/null | awk -v a="$OLD/" -v b="$FOUND/" -v c="$OLD " -v me=$$ \
  '$2 != me && (index($0, a) || index($0, b) || index($0" ", c)) {print $1, $2, $4, $NF}' | sort -u || true)
if [[ -n $alive55737 || -n $procs || -n $held ]]; then
  print "PID 55737: ${alive55737:-gone}"
  if [[ -n $procs ]]; then print "matching processes:\n$procs"; fi
  if [[ -n $held ]]; then print "processes holding files under the old checkouts:\n$held"; fi
  (( REHEARSAL )) || die "a backfill/ingest/archive process or a holder of the old checkouts is alive"
fi

typeset -A WT        # branch -> old worktree path
typeset -a extra
cur=""
for line in "${(@f)$(git -C "$OLD" worktree list --porcelain)}"; do
  case $line in
    worktree\ *) cur=${line#worktree }; [[ $cur == $OLD || $cur == $OLD/.worktrees/* || $cur == $FOUND ]] || extra+=$cur ;;
    branch\ refs/heads/*) WT[${line#branch refs/heads/}]=$cur ;;
    prunable*) die "worktree $cur is prunable (missing); prune or restore it first" ;;
  esac
done
(( ${#extra} == 0 )) || die "worktrees outside $ROOT (another agent's checkout?): ${(j:, :)extra}"
for b p in ${(kv)WT}; do
  [[ -z $(git -C "$p" status --porcelain) ]] || { git -C "$p" status --short; die "worktree $p ($b) has uncommitted changes"; }
done
[[ -z $(git -C "$OLD" stash list) ]] || die "the code repo has stashes; apply or drop them first"

BRANCHES=(${(f)"$(git -C "$OLD" for-each-ref --format='%(refname:short)' refs/heads | grep -vx main)"})
(( ${BRANCHES[(Ie)ui]} )) || die "no ui branch in $OLD"
for b in $BRANCHES; do
  ! G show-ref -q --verify refs/heads/$b || die "branch $b exists in the outer repo already"
done
print "branches: ${BRANCHES[*]}"
AUTHOR=$(sed -nE 's/^ *git_author: *"(.*) <(.*)>".*/\1|\2/p' $ROOT/agents/state/workspace.yaml)
[[ -n $AUTHOR ]] || die "no git_author in agents/state/workspace.yaml"
export TZ=UTC GIT_AUTHOR_NAME=${AUTHOR%|*} GIT_AUTHOR_EMAIL=${AUTHOR#*|}
export GIT_COMMITTER_NAME=${AUTHOR%|*} GIT_COMMITTER_EMAIL=${AUTHOR#*|}
export GIT_AUTHOR_DATE="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
export GIT_COMMITTER_DATE="$GIT_AUTHOR_DATE"
OUTER=$(G rev-parse main)
print "outer main $OUTER; undo before step 2: git -C $ROOT update-ref -d refs/heads/<branch> for each imported branch"

# ---------- 1. import and fold ----------
say "import"
G fetch -q --no-tags "$OLD" '+refs/heads/*:refs/fold/code/*'
outer_names=(${(f)"$(G ls-tree --name-only $OUTER | grep -vx .gitignore)"})

gitignore_blob() {  # $1 code commit
  { G show ${OUTER}:.gitignore 2>/dev/null | grep -vxE '/weather-signal(-\*)?/' || true
    G show ${1}:.gitignore 2>/dev/null || true
    print -l '' '# one repo, code at the root (agents/tools/fold-repo.sh)' \
      /.worktrees/ /retired/ .venv/ .venv-connect/ .databricks/ dist/ build/ '*.egg-info/'
  } | awk 'NF == 0 || /^#/ {print; next} !seen[$0]++' | G hash-object -w --stdin
}

typeset -A FOLDED
for b in $BRANCHES; do
  code=$(G rev-parse refs/fold/code/$b)
  clash=(${(f)"$(G ls-tree --name-only $code | grep -vx .gitignore | grep -Fx -f <(print -l $outer_names) || true)"})
  (( ${#clash} == 0 )) || die "branch $b has top-level names the outer repo has: ${clash[*]}"
  tree=$({ G ls-tree $OUTER | grep -v $'\t.gitignore$'; G ls-tree $code | grep -v $'\t.gitignore$'
           printf '100644 blob %s\t.gitignore\n' $(gitignore_blob $code); } | G mktree)
  FOLDED[$b]=$(print "Fold the weather-signal code into this repository, at the root

Second parent: weather-signal ${code}. agents/ is unchanged from ${OUTER}." \
    | G commit-tree $tree -p $OUTER -p $code)
  G update-ref refs/heads/$b ${FOLDED[$b]} ""
  print "  $b: ${code[1,9]} -> ${FOLDED[$b][1,9]}"
done

# ---------- 2. main, then the record's path fixes ----------
say "main -> folded ui"
G merge -q --ff-only ${FOLDED[ui]}

say "path fixes in the live record"
LIVEFILES=($ROOT/agents/tools/*~*/(fold-repo.sh|secret-scan.py|move-workspace.sh)(.) $ROOT/agents/state/state.md
  $ROOT/agents/AGENTS.md $ROOT/agents/CLAUDE.md $ROOT/agents/brief.md $ROOT/agents/knowledge/*.md(.)
  $ROOT/agents/targets/*/(AGENTS|INTAKE|PLAN).md(.)
  $ROOT/agents/targets/weather-signal/products/(bootstrap|wmt-switch|wmt-fetch)/plan.md(.))
changed=()
for f in $LIVEFILES; do
  before=$(shasum < $f)
  perl -0pi -e '
    s#Code: not started\. Planned at `[^`]*`, its own git repository\.#Code: at the root of this repository (`databricks.yml`, `src/`, `tests/` beside `agents/`), folded in 2026-11-18; branches checked out under `.worktrees/`.#;
    s#It.d live at `~/Developer/databricks/weather-signal/` as its own git repository\. This `agents/`\nfolder stays the crew.s record and never ships with it\.#The code lives at the root of `~/Developer/tempstock/databricks`, one repository with this `agents/`\nfolder beside it (owner, 2026-11-18: one repo, code at the root).#;
    s#(?<![\w.-])weather-signal/\.worktrees/#.worktrees/#g;
    s#(Developer/tempstock/databricks)/weather-signal-(foundation|agent)(?![\w-])#$1/.worktrees/$2#g;
    s#\$W/weather-signal-foundation#\$W/.worktrees/foundation#g;
    s#(Developer/tempstock/databricks)/weather-signal(?![\w.-])#$1#g;
  ' $f
  [[ $(shasum < $f) == $before ]] || changed+=$f
done
pm=$ROOT/agents/archive/path-moves.md
if [[ -e $pm ]]; then pm=$ROOT/agents/archive/path-moves-$STAMP.md; fi
cat > $pm <<EOF
# Path moves: weather-signal folded into the workspace repo ($STAMP, agents/tools/fold-repo.sh)

| Old path | New path |
|---|---|
| \`weather-signal/\` (its own repo, branch main empty) | the repo root, branch \`main\` = folded \`ui\` |
| \`weather-signal/.worktrees/<branch>/\` | \`.worktrees/<branch>/\` |
| \`weather-signal-foundation/\` | \`.worktrees/foundation/\` |
| \`weather-signal/\`, \`weather-signal-foundation/\` (old repo, kept) | \`retired/weather-signal-$STAMP/\`, \`retired/weather-signal-foundation-$STAMP/\` |
EOF
changed+=$pm
G add -- ${changed#$ROOT/}
G commit -q -m "Paths: code at the root, checkouts under .worktrees/ after the fold"
print -l "  changed:" ${changed#$ROOT/}

# ---------- 3. worktrees ----------
say "worktrees"
for b in $BRANCHES; do
  dst=$ROOT/.worktrees/${b//\//-}
  G worktree add -q $dst $b
  src=${WT[$b]:-}
  for d in .databricks app/.databricks; do
    if [[ -n $src && -d $src/$d ]]; then mkdir -p ${dst}/${d:h}; cp -ac $src/$d $dst/$d; print "  $b: copied $d"; fi
  done
done

# ---------- 4. venvs ----------
# `--all-groups` cannot resolve: pyproject declares spark and connect as conflicting groups,
# so .venv takes the default groups and .venv-connect takes dev + connect, as before the fold.
say "venvs"
failed=()
sync_one() {  # dir venv-name
  local d=$1 v=$2
  if [[ $v == .venv ]]; then (cd $d && uv sync -q --locked --all-extras)
  else (cd $d && UV_PROJECT_ENVIRONMENT=.venv-connect uv sync -q --locked --all-extras --no-default-groups --group dev --group connect)
  fi && print "  built $d/$v" || failed+="$d/$v"
  return 0
}
sync_one $ROOT .venv; sync_one $ROOT .venv-connect
for b in $BRANCHES; do
  dst=$ROOT/.worktrees/${b//\//-}
  sync_one $dst .venv
  if [[ -n ${WT[$b]:-} && -d ${WT[$b]}/.venv-connect ]]; then sync_one $dst .venv-connect; fi
done

# ---------- 5. old repo aside, scan, summary ----------
say "old repo to retired/"
mkdir -p $ROOT/retired
R1=$ROOT/retired/weather-signal-$STAMP R2=$ROOT/retired/weather-signal-foundation-$STAMP
mv $OLD $R1; mv $FOUND $R2
git -C $R1 worktree repair $R2 $R1/.worktrees/*(/N) 2>&1 | sed 's/^/  /'
G update-ref -d refs/fold/code/main 2>/dev/null || true
for b in $BRANCHES; do G update-ref -d refs/fold/code/$b; done

say "secret scan of every ref"
scan=$(python3 -I $ROOT/agents/tools/secret-scan.py $ROOT); print $scan

say "summary"
G log --oneline -3 main
print "commits touching src/ reachable from main: $(G rev-list --count main -- src/)"
G worktree list
G status --short | head -5
(( ${#failed} == 0 )) || { print "venv sync failed: ${failed[*]}"; exit 4; }
[[ $scan == *"hits 0"* ]] || { print "SECRET SCAN HIT: do not push"; exit 5; }
print "fold done; nothing pushed. Delete $ROOT/retired/ when satisfied."
