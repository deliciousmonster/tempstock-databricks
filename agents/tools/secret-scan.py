"""Scan every blob reachable from any ref of a git repo for credential shapes and known values.
Prints commit, path and rule only; never the matched value. Usage: python3 -I secret-scan.py REPO"""
import os, re, subprocess, sys
from pathlib import Path

repo = sys.argv[1]
def git(*a, inp=None):
    return subprocess.run(["git", "-C", repo, *a], input=inp, capture_output=True, check=True).stdout

RULES = {
    "databricks-pat": rb"dapi[0-9a-f]{32}",
    "databricks-oauth-secret": rb"dose[0-9a-f]{32}",
    "anthropic-key": rb"sk-ant-[A-Za-z0-9_\-]{20,}",
    "github-token": rb"(gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{40,})",
    "jwt": rb"eyJ[A-Za-z0-9_\-]{10,}\.eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}",
    "client-secret-assign": rb"(?i)client_secret\s*[:=]\s*[\"']?[A-Za-z0-9_\-]{16,}",
    "token-assign": rb"(?im)^\s*token\s*=\s*[\"']?[A-Za-z0-9._\-]{16,}[\"']?\s*$",
    "databrickscfg-section": rb"(?m)^\[DEFAULT\]\s*\n\s*host\s*=",
    "alphavantage-apikey-param": rb"(?i)apikey=[A-Z0-9]{16}\b",
    "private-key": rb"-----BEGIN [A-Z ]*PRIVATE KEY-----",
}
known = {}
for name, p in [("alphavantage-key-value", "~/.config/alphavantage/API_KEY"),
                ("alphavantage-workato-key-value", "~/.config/alphavantage/API_KEY_WORKATO")]:
    f = Path(p).expanduser()
    if f.exists() and f.read_bytes().strip():
        known[name] = f.read_bytes().strip()

objs = git("rev-list", "--all", "--objects").decode().splitlines()
blob_path = {}
for line in objs:
    sha, _, path = line.partition(" ")
    if path:
        blob_path.setdefault(sha, set()).add(path)
types = git("cat-file", "--batch-check=%(objectname) %(objecttype) %(objectsize)",
            inp="\n".join(blob_path).encode()).decode().split("\n")
blobs = [t.split()[0] for t in types if t and t.split()[1] == "blob"]
hits, scanned, nbytes = [], 0, 0
for sha in blobs:
    data = git("cat-file", "blob", sha)
    scanned += 1; nbytes += len(data)
    found = [r for r, rx in RULES.items() if re.search(rx, data)]
    found += [n for n, v in known.items() if v in data]
    for r in found:
        commits = git("log", "--all", "--format=%h", f"--find-object={sha}").decode().split()
        hits.append((r, sorted(blob_path[sha]), commits))
paths = set(p for s in blob_path.values() for p in s)
names = [p for p in paths if Path(p).name in (".databrickscfg", ".env", "credentials.json", "token-cache.json")]
print(f"repo {repo}: refs {len(git('for-each-ref').splitlines())}, commits {len(git('rev-list','--all').split())}, blobs scanned {scanned}, bytes {nbytes}")
print(f"known values checked: {sorted(known)}; rules: {sorted(RULES)}")
print(f"credential-named paths in history: {sorted(names) or 'none'}")
for r, ps, cs in hits:
    print(f"HIT rule={r} paths={ps} commits(introduced or carried)={cs[:6]}{'...' if len(cs)>6 else ''}")
print(f"hits {len(hits)}")
