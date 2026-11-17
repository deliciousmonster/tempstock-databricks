const ISO = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:\d{2})$/;
const MAX_AGE = 75 * 60e3, SKEW = 5 * 60e3;
function ts(v, required = true) {
  if (v === null && !required) return null;
  if (typeof v !== "string" || !ISO.test(v)) throw new RangeError("unreadable");
  const t = Date.parse(v); if (!Number.isFinite(t)) throw new RangeError("unreadable"); return t;
}
function integrityState(row, now) {
  if (row.guarded_tables !== 2 || row.open_incident == null) return "not_set_up";
  if (row.open_incident) return "held";
  if (row.audit_problem) return "flagged";
  let n, readAt, asOf, written, post;
  try {
    n = ts(now); readAt = ts(row.read_at); asOf = ts(row.as_of);
    written = ts(row.written_at ?? null, false); post = ts(row.post_verified_as_of ?? null, false);
  } catch (e) { return "unreadable"; }
  const age = n - readAt;
  if (age > MAX_AGE || age < -SKEW) return "stale";
  if (post === null || post <= (written ?? asOf)) return "awaiting";
  return "verified";
}
const f = JSON.parse(require("fs").readFileSync(process.argv[2], "utf8"));
let bad = 0;
for (const c of f.cases) {
  const row = { ...f.base, ...c.with };
  const now = c.now_is_read_at ? row.read_at : (c.now ?? f.now);
  const got = integrityState(row, now); bad += got !== c.want;
  console.log(`${got === c.want ? "ok " : "BAD"} ${c.name.padEnd(32)} ${got}`);
}
console.log("js mismatches:", bad);
