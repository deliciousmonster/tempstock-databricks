#!/bin/zsh
# Scan a staged tree (a git repo with one commit). Prints counts and non-secret context only.
cd "$1" || exit 2
echo "== commit"; git log --format='commits: %H %an <%ae> | committer %cn <%ce>' | cat; echo "commit count: $(git rev-list --count HEAD)"
echo "== denylist (terms file never printed; hits by term line number)"
~/Developer/crews/crewkit/.venv/bin/crewkit denylist --dir . > /tmp/_dl.$$ 2>&1
echo "structural hits (paths, emails): $(grep -vc ': term [0-9]*$' /tmp/_dl.$$)"
grep -E ': term [0-9]+$' /tmp/_dl.$$ | awk '{print "term "$NF}' | sort | uniq -c; rm -f /tmp/_dl.$$
echo "== secret patterns"
git ls-files | xargs grep -nIE "AIza[0-9A-Za-z_-]{20,}|sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}|github_pat_|gho_[A-Za-z0-9]{20,}|xox[baprs]-|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE|dapi[0-9a-f]{20,}|eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{10,}|Bearer [A-Za-z0-9._-]{20,}|(apikey|api_key|token|secret|password)[\"']?\s*[:=]\s*[\"'][A-Za-z0-9_/+=-]{16,}[\"']" | cut -c1-120 | sed 's/^/HIT /'
echo "secret-pattern hits above (none listed = none)"
K=$(tr -d '[:space:]' < ~/.config/alphavantage/API_KEY 2>/dev/null)
if [ -n "$K" ]; then echo "alphavantage key file value: files $(git ls-files | xargs grep -lF -- "$K" | wc -l | tr -d ' '), in history $(git log -p | grep -cF -- "$K")"; else echo "alphavantage key file: not readable"; fi
echo "== absolute home paths (excluding /Workspace/Users)"
git ls-files | xargs grep -nI "/Users/[A-Za-z]\|/home/[a-z]" | grep -v "Workspace/Users" | cut -c1-110
echo "== workspace host and org ids"
git ls-files | grep -v '^uv.lock$' | xargs grep -nIiE "dbc-[0-9a-f]{8}|7e43cec9|5614ef5d|\bo=[0-9]{8,}|\.cloud\.databricks\.com|azuredatabricks" | grep -v uPlot | cut -c1-110
echo "== emails outside example/noreply"
git ls-files | xargs grep -noIE "[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[a-z]{2,}" | grep -vE "@(example\.(com|org)|users\.noreply)" | cut -c1-110
echo "== names"
git ls-files | xargs grep -nIiE "jaxon|jrepp|lovelytics|repp\b" | cut -c1-110
echo "== excluded paths present?"
git ls-files | grep -E "^(agents|\.claude/(settings|agents|skills)|\.worktrees)/|\.env|\.pem|\.key$" || echo none
echo "== credit"
grep -c "Open-Meteo.com (CC BY 4.0)" README.md app/static/index.html app/ws_ui/main.py presentation/deck.md
