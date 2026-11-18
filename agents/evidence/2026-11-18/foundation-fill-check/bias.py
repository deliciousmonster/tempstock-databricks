"""Anomaly bias when metros are left out: national normal vs per-metro anomalies, from dev observed daily."""
import sys, numpy as np, pandas as pd
obs = pd.read_csv(sys.argv[1], dtype={"cbsa_code": str}, parse_dates=["date"])
m = pd.read_csv(sys.argv[2], dtype={"cbsa_code": str}).set_index("cbsa_code")["weight"]
T = obs.pivot(index="date", columns="cbsa_code", values="t_mean").dropna()
T = T[m.index]; w = m.values
doy = T.index.dayofyear; yrs = T.index.year
norm_m = T[(yrs >= 1991) & (yrs <= 2020)].groupby(doy[(yrs >= 1991) & (yrs <= 2020)]).mean()
A = T.values - norm_m.loc[doy].values           # per-metro anomaly
full = A @ w / w.sum()                           # national anomaly (equal under both methods)
def bias(drop, per_metro):
    keep = np.ones(len(w), bool); keep[list(drop)] = False
    wk = w * keep
    if per_metro:
        return A @ wk / wk.sum() - full
    return T.values @ wk / wk.sum() - T.values @ w / w.sum()  # national normal: index shift
order = np.argsort(-w); rng = np.random.default_rng(0)
cases = {"NY alone": [order[0]], "top 2": order[:2], "top 5": order[:5], "bottom 5": order[-5:]}
for k in range(20): cases[f"random 5 #{k}"] = rng.choice(len(w), 5, replace=False)
print(f"{len(T)} days, {len(w)} metros; daily national anomaly sd {full.std():.2f}")
print(f"{'left out':14} {'w out':>6} | {'national: mean':>14} {'p95|.|':>7} {'max|.|':>7} | {'per-metro: mean':>15} {'p95|.|':>7} {'max|.|':>7}")
worst = {False: 0, True: 0}
for name, d in cases.items():
    r = []
    for pm in (False, True):
        b = bias(d, pm); r += [b.mean(), np.percentile(abs(b), 95), abs(b).max()]
        worst[pm] = max(worst[pm], abs(b).max())
    if not name.startswith("random") or name.endswith("#0"):
        print(f"{name:14} {w[list(d)].sum():6.3f} | {r[0]:+14.2f} {r[1]:7.2f} {r[2]:7.2f} | {r[3]:+15.2f} {r[4]:7.2f} {r[5]:7.2f}")
singles = {pm: max(abs(bias([i], pm)).max() for i in range(len(w))) for pm in (False, True)}
print(f"worst single metro: national {singles[False]:.2f}, per-metro {singles[True]:.2f}")
print(f"worst over the named and 20 random 5-metro drops: national {worst[False]:.2f}, per-metro {worst[True]:.2f}")
for W in (0.90, 0.95):
    ok = [i for i in range(len(w)) if w[i] <= 1 - W]
    print(f"weight floor {W}: single metros allowed {len(ok)}; worst national bias among them {max(abs(bias([i], False)).max() for i in ok):.2f}")

print("\nworst |bias| over drops of 1 to 5 metros that keep the weight share >= floor (all singles, 2000 random subsets)")
subs = [[i] for i in range(len(w))] + [list(rng.choice(len(w), rng.integers(2, 6), replace=False)) for _ in range(2000)]
print(f"{'floor':>6} {'subsets':>8} | {'national p95':>12} {'max':>6} | {'per-metro p95':>13} {'max':>6}")
for W in (0.0, 0.95, 0.97, 0.98, 0.99):
    ok = [d for d in subs if w[d].sum() <= 1 - W + 1e-12]
    r = []
    for pm in (False, True):
        bs = [bias(d, pm) for d in ok]
        r += [max(np.percentile(abs(b), 95) for b in bs), max(abs(b).max() for b in bs)]
    print(f"{W:6.2f} {len(ok):8d} | {r[0]:12.2f} {r[1]:6.2f} | {r[2]:13.2f} {r[3]:6.2f}")
print("weights: max %.3f, 5th largest %.3f, median %.4f, smallest %.4f" % (w.max(), np.sort(w)[-5], np.median(w), w.min()))
