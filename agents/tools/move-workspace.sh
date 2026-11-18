#!/bin/zsh
# Move the weather-signal workspace to a new parent folder and repair what pins the old path.
# Handles both layouts: code in weather-signal/ (before fold-repo.sh) or code at the root.
# Usage: move-workspace.sh <old> <new>   e.g. ~/Developer/tempstock/databricks ~/Developer/tempstock/databricks
# Run only when no crew agent, backfill or job loop is using <old>.
set -euo pipefail
OLD=${1:A}; NEW=${2:A}
[[ -d $OLD/agents && ( -d $OLD/weather-signal || -d $OLD/.git ) ]] || { echo "not a workspace: $OLD"; exit 2; }
[[ ! -e $NEW ]] || { echo "already exists: $NEW"; exit 2; }
# A process whose only hold is its working directory survives a move; any open file does not.
held=$(lsof +D "$OLD" 2>/dev/null | awk 'NR>1 && $4 != "cwd" {print $1, $2, $9}' | sort -u || true)
if [[ -n $held ]]; then
  echo "processes still hold files under $OLD:"; echo "$held"; exit 3
fi
mkdir -p "${NEW:h}"
mv "$OLD" "$NEW"

# Git worktrees record absolute paths both ways.
if [[ -d $NEW/weather-signal/.git ]]; then
  git -C "$NEW/weather-signal" worktree repair "$NEW"/weather-signal-foundation(/N) "$NEW"/weather-signal/.worktrees/*(/N)
  git -C "$NEW/weather-signal" worktree list
else
  git -C "$NEW" worktree repair "$NEW"/.worktrees/*(/N)
  git -C "$NEW" worktree list
fi

# Virtualenvs pin absolute paths in their scripts; rebuild each one.
for cfg in "$NEW"/**/pyvenv.cfg(DN); do
  venv=${cfg:h}; proj=${venv:h}; name=${venv:t}
  [[ -f $proj/pyproject.toml ]] || continue
  rm -rf "$venv"
  if [[ $name == .venv-connect ]]; then
    (cd "$proj" && UV_PROJECT_ENVIRONMENT=.venv-connect uv sync -q --no-default-groups --group dev --group connect)
  else
    (cd "$proj" && uv sync -q)
  fi
  echo "rebuilt $venv"
done

# Claude Code keys project memory by path; copy it (the old copy stays).
P_OLD=~/.claude/projects/${OLD//\//-}; P_NEW=~/.claude/projects/${NEW//\//-}
if [[ -d $P_OLD/memory && ! -e $P_NEW/memory ]]; then
  mkdir -p "$P_NEW" && cp -R "$P_OLD/memory" "$P_NEW/memory" && echo "memory copied to $P_NEW"
fi

# Paths written into the record's live files (journal and evidence stay as history).
grep -rIl "$OLD" "$NEW/agents/state" "$NEW/agents/tools" "$NEW/agents/AGENTS.md" "$NEW/agents/brief.md" 2>/dev/null \
  | while read f; do sed -i '' "s#$OLD#$NEW#g" "$f"; echo "path updated: $f"; done
echo "moved $OLD -> $NEW"
