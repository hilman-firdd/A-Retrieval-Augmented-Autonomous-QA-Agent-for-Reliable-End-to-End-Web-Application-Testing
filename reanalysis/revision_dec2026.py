"""Analyses for the JUITA major revision (reviewer report of 2 Dec 2026). Read-only on logs and ratings; nothing is
simulated except seeded Monte Carlo draws, which are labelled as such.

Run from the package root:
    python3 -I reanalysis/revision_dec2026.py . reanalysis/revision_dec2026.json

Outputs: reanalysis/revision_dec2026.json, reanalysis/fig_tau_sweep.png, reanalysis/fig2_gate_v2.png

R8  : threshold sweep (coverage, escalation recall, auto-acceptance error) on A0 and on the 57 unique steps.
R12 : scenario-aware randomisation: escalate, in every scenario, as many steps as the full gate did there, but pick
      them at random; probability of catching at least as many non-accepted steps as the full gate.
R5  : how the 26 completions (all from the repeated-step rule) relate to reviewer-supported success and to full
      criterion coverage.
R11 : why some paired bootstrap intervals have zero width; discordant scenario pairs and Newcombe (1998, method 10)
      intervals for the paired difference.
R4  : run-to-run variability of automatic completion over the three Qwen3 4B and three Qwen3 8B repetitions.
R16 : representative steps (accepted, incorrectly accepted, escalated) for the manuscript.
"""
import sys, os, json, csv, collections, runpy, io, contextlib
from math import sqrt
import numpy as np
from statsmodels.stats.proportion import proportion_confint

ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
OUTP = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "reanalysis", "revision_dec2026.json")
RQ = os.path.join(ROOT, "raqa")
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = {}

# reuse the published gate analysis (same items, same majority rule, same gate definitions). It is run from its own
# folder, as REPLICATION.md does; it rewrites fig_data.json and table_iv_unique.json there with identical content.
_argv, _cwd = sys.argv[:], os.getcwd()
_tmp = os.path.join(HERE, "_tmp_gate.json")
os.chdir(HERE); sys.argv = ["gate_irr_reanalysis.py", os.path.abspath(os.path.join(_cwd, ROOT)), _tmp]
with contextlib.redirect_stdout(io.StringIO()):
    G = runpy.run_path(os.path.join(HERE, "gate_irr_reanalysis.py"))
sys.argv = _argv; os.chdir(_cwd)
if os.path.exists(_tmp): os.remove(_tmp)

occ, uniq, gates, eval_gate, TAU = G["occ"], G["uniq"], G["gates"], G["eval_gate"], G["TAU"]
A0 = [o for o in occ if o["cfg"] == "A0"]
FULL = gates["full (as implemented)"]
cp = lambda k, n: [round(100 * x, 1) for x in proportion_confint(k, n, method="beta")] if n else None

# ---------------------------------------------------------------- R8: threshold sweep
def sweep(rows):
    grid = [round(x, 3) for x in np.arange(0.0, 1.0001, 0.025)]
    out = []
    for t in grid:
        if t == 0.0: continue  # tau = 0 accepts everything, including c_t = 0
        r = eval_gate(rows, FULL, t)
        out.append(dict(tau=t, coverage_pct=round(100 * r["coverage"], 1),
                        escalation_recall_pct=None if r["esc_recall"] is None else round(100 * r["esc_recall"], 1),
                        auto_acceptance_error_pct=None if r["auto_err"] is None else round(100 * r["auto_err"], 1),
                        auto_err_cp95=None if r["auto_err_cp"] is None else [round(100 * x, 1) for x in r["auto_err_cp"]],
                        tp=r["tp"], fn=r["fn"], fp=r["fp"], tn=r["tn"], kappa=r["kappa"]))
    return out
OUT["R8_tau_sweep"] = {"A0 (21 rated steps)": sweep(A0), "57 unique steps (retrieval configurations)": sweep(uniq)}
vals = sorted({round(o["c_t"], 3) for o in uniq})
OUT["R8_distinct_c_t_unique"] = vals
# decision regions: tau values between consecutive distinct c_t values give identical decisions
OUT["R8_decision_regions_unique"] = [dict(tau_from_exclusive=vals[i], tau_to_inclusive=vals[i + 1],
                                          **{k: v for k, v in eval_gate(uniq, FULL, vals[i + 1]).items() if k in ("tp", "fn", "fp", "tn", "kappa", "coverage")})
                                     for i in range(len(vals) - 1)]

import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"font.family": "serif", "font.size": 11, "mathtext.fontset": "stix"})
fig, ax = plt.subplots(figsize=(6.2, 3.6), dpi=600)
s = OUT["R8_tau_sweep"]["57 unique steps (retrieval configurations)"]
tt = [x["tau"] for x in s]
ax.step(tt, [x["coverage_pct"] for x in s], where="post", color="black", lw=1.6, label="Coverage (auto-accepted share)")
ax.step(tt, [x["escalation_recall_pct"] for x in s], where="post", color="0.45", lw=1.6, ls="--", label="Escalation recall")
ax.step(tt, [x["auto_acceptance_error_pct"] for x in s], where="post", color="0.25", lw=1.6, ls=":", label="Auto-acceptance error")
ax.axvline(TAU, color="0.6", lw=0.9)
ax.text(TAU + 0.01, 3, r"$\tau$ = 0.8", fontsize=10, color="0.3")
ax.set_xlim(0.025, 1.0); ax.set_ylim(0, 105)
ax.set_xlabel(r"Threshold $\tau$"); ax.set_ylabel("Percent (57 unique steps)")
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=3, fontsize=8.5, frameon=False)
plt.tight_layout(); plt.savefig(os.path.join(HERE, "fig_tau_sweep.png"), dpi=600); plt.close()

# ---------------------------------------------------------------- R12: scenario-aware randomisation
def scenario_aware(rows, draws=200_000, seed=2026):
    r = [x for x in rows if x["human_ok"] is not None]
    by = collections.defaultdict(list)
    for x in r: by[x["scen"]].append(x)
    obs = sum(1 for x in r if FULL(x) < TAU and x["human_ok"] == 0)
    B = sum(1 for x in r if x["human_ok"] == 0); E = sum(1 for x in r if FULL(x) < TAU)
    rng = np.random.default_rng(seed)
    hits = np.zeros(draws, dtype=np.int32)
    for sc, xs in by.items():
        e = sum(1 for x in xs if FULL(x) < TAU)
        bad = np.array([x["human_ok"] == 0 for x in xs], dtype=np.int32)
        if e == 0 or bad.sum() == 0: continue
        if e >= len(xs): hits += bad.sum(); continue
        # random subset of size e in this scenario, for every draw
        keys = rng.random((draws, len(xs)))
        pick = np.argsort(keys, axis=1)[:, :e]
        hits += bad[pick].sum(axis=1)
    p = float((hits >= obs).mean())
    return dict(n_rated=len(r), non_accepted=B, escalated_by_full_gate=E, caught_by_full_gate=obs,
                scenarios=len(by), random_mean_caught=round(float(hits.mean()), 2),
                random_95pct_range=[int(np.percentile(hits, 2.5)), int(np.percentile(hits, 97.5))],
                p_random_ge_observed=p, p_upper_if_zero=None if p > 0 else 1.0 / draws, draws=draws, seed=seed,
                unconstrained_hypergeometric_p=G["hyper_ge"](len(r), B, E, obs))
OUT["R12_scenario_aware_random_gate"] = {"A0": scenario_aware(A0), "57 unique steps": scenario_aware(uniq)}

# ---------------------------------------------------------------- R5: what the 26 completions were
trace_csv = list(csv.DictReader(open(os.path.join(ROOT, "appendix", "verified_success_trace.csv"), encoding="utf-8")))
comp = [r for r in trace_csv if r["done"] == "True"]
OUT["R5_completions"] = dict(
    completed_episodes=len(comp),
    on_must_pass_scenarios=sum(r["expected"] == "PASS" for r in comp),
    on_must_fail_scenario=sum(r["expected"] == "FAIL" for r in comp),
    reviewer_supported_correct_oracle=sum(r["correct_oracle"] == "1" for r in comp),
    covering_every_criterion=sum(r["all_criteria"] == "1" for r in comp),
    covering_no_criterion=sum(r["criteria_covered_by_majority"] == "" for r in comp),
    by_config={c: dict(done=sum(r["config"] == c for r in comp),
                       correct_oracle=sum(r["config"] == c and r["correct_oracle"] == "1" for r in comp),
                       all_criteria=sum(r["config"] == c and r["all_criteria"] == "1" for r in comp))
               for c in sorted({r["config"] for r in comp})})

# ---------------------------------------------------------------- R11: zero-width bootstrap intervals
prereg = json.load(open(os.path.join(ROOT, "scenarios", "prereg-ablation.json")))["in"]
scen17 = sorted(prereg)
succ = collections.defaultdict(dict)
for r in trace_csv: succ[r["config"]][r["scenario"]] = int(r["correct_oracle"])
def paired_table(cfg):
    a = b = c = d = 0
    for s in scen17:
        x, y = succ[cfg].get(s, 0), succ["A0"].get(s, 0)
        if x and y: a += 1
        elif x and not y: b += 1
        elif y and not x: c += 1
        else: d += 1
    return a, b, c, d
def wilson(k, n, z=1.959964):
    if n == 0: return (0.0, 1.0)
    p = k / n; den = 1 + z * z / n; cen = (p + z * z / (2 * n)) / den
    half = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return cen - half, cen + half
def newcombe10(a, b, c, d, z=1.959964):
    """Newcombe (1998) method 10 for the difference of paired proportions (config minus A0); a = both succeed,
    b = config only, c = A0 only, d = neither. Returns percentage points."""
    n = a + b + c + d
    p1, p2 = (a + b) / n, (a + c) / n
    l1, u1 = wilson(a + b, n, z); l2, u2 = wilson(a + c, n, z)
    num = a * d - b * c
    den = sqrt((a + b) * (c + d) * (a + c) * (b + d))
    if den == 0: phi = 0.0
    else:
        phi = (max(num - n / 2, 0) if num > 0 else num) / den
    dlt = p1 - p2
    lo = dlt - sqrt((p1 - l1) ** 2 - 2 * phi * (p1 - l1) * (u2 - p2) + (u2 - p2) ** 2)
    hi = dlt + sqrt((p2 - l2) ** 2 - 2 * phi * (p2 - l2) * (u1 - p1) + (u1 - p1) ** 2)
    return round(100 * dlt, 1), round(100 * lo, 1), round(100 * hi, 1)
OUT["R11_paired_correct_oracle_vs_A0"] = {}
for cfg in ("A1", "A2", "A3", "A6", "A7"):
    a, b, c, d = paired_table(cfg)
    dl, lo, hi = newcombe10(a, b, c, d)
    OUT["R11_paired_correct_oracle_vs_A0"][cfg] = dict(both=a, config_only=b, A0_only=c, neither=d,
                                                        discordant=b + c, diff_pp=dl, newcombe10_95=[lo, hi])

# ---------------------------------------------------------------- R4: run-to-run variability (automatic completion)
def load(label):
    p = os.path.join(RQ, "runs", label, "results.json")
    return json.load(open(p)) if os.path.exists(p) else None
MODELS = {"Qwen3 4B": ["abl", "abl4b-r2", "abl4b-r3"], "Qwen3 8B": ["abl8b-r1", "abl8b-r2", "abl8b-r3"]}
var = {}
for m, prefs in MODELS.items():
    var[m] = {}
    for c in ("A0", "A1", "A2", "A3", "A6", "A7"):
        runs = [load(f"{p}-{c}") for p in prefs]
        if any(r is None for r in runs): continue
        per = []
        for r in runs:
            ok = [s for s in r if not s.get("infraError")]
            per.append(dict(done=sum(bool(s["done"]) for s in ok), assessable=len(ok), infra_errors=len(r) - len(ok)))
        pct = [100 * x["done"] / x["assessable"] for x in per]
        ids = [{s["id"]: s for s in r} for r in runs]
        common = sorted(set.intersection(*[set(k for k, v in d.items() if not v.get("infraError")) for d in ids]))
        same = sum(len({bool(d[i]["done"]) for d in ids}) == 1 for i in common)
        fp = lambda s: json.dumps([[t.get("type"), t.get("role"), t.get("name"), t.get("attribute"), t.get("value")] for t in s["trace"]])
        same_trace = sum(len({fp(d[i]) for d in ids}) == 1 for i in common)
        var[m][c] = dict(per_run=[f"{x['done']}/{x['assessable']}" for x in per],
                         completion_pct=[round(x, 1) for x in pct], range_pp=round(max(pct) - min(pct), 1),
                         mean_pct=round(float(np.mean(pct)), 1), sd_pp=round(float(np.std(pct, ddof=1)), 1),
                         scenarios_assessable_in_all_runs=len(common), same_outcome_all_runs=same,
                         identical_step_sequence_all_runs=same_trace)
OUT["R4_run_to_run"] = var

# ---------------------------------------------------------------- R16: representative steps
key = json.load(open(os.path.join(RQ, "review", "KEY-jangan-dibagikan.json")))
traces = G["traces"]
def describe(o):
    t = traces[(f"abl-{o['cfg']}", o["scen"], o["step"])]
    target = f"{t.get('role') or ''} \"{t.get('name') or ''}\"".strip()
    extra = f" {t.get('attribute')}={t.get('value')!r}" if t["type"] == "expectAttribute" else (f" value={t.get('value')!r}" if t.get("value") else "")
    return dict(item=o["item"], config=o["cfg"], scenario=o["scen"], step=f"{t['type']} {target}{extra}",
                c_act=o["c_act"], c_loc=round(o["c_loc"], 3), c_orc=o["c_orc"], c_t=round(o["c_t"], 3),
                gate="auto-accepted" if FULL(o) >= TAU else "escalated", self_referential=o["selfref"],
                raters_majority={0: "accept", 1: "edit", 2: "reject"}.get(o["majority"]))
rated = [o for o in uniq if o["human_ok"] is not None]
groups = {
    "auto-accepted, raters accepted": [o for o in rated if FULL(o) >= TAU and o["human_ok"] == 1],
    "auto-accepted, raters did not accept (incorrect acceptance)": [o for o in rated if FULL(o) >= TAU and o["human_ok"] == 0],
    "escalated by the self-referential rule, raters did not accept": [o for o in rated if o["selfref"] and o["human_ok"] == 0],
    "escalated by the locator score": [o for o in rated if not o["selfref"] and o["c_loc"] < TAU and o["c_act"] >= TAU],
}
OUT["R16_examples"] = {g: [describe(o) for o in sorted(xs, key=lambda o: (o["scen"], o["item"]))] for g, xs in groups.items()}
OUT["R16_group_sizes"] = {g: len(xs) for g, xs in groups.items()}

# ---------------------------------------------------------------- Fig. 2 (v2): larger text, grey scale, intervals
FD = json.load(open(os.path.join(HERE, "fig_data.json")))
T4 = json.load(open(os.path.join(HERE, "table_iv_unique.json")))
order = [("full (as implemented)", "Full gate"), ("self-ref rule only", "Self-referential rule only"),
         ("min(c_act,c_loc,c_orc), no self-ref rule", "Three signals, no rule"), ("c_loc only", r"$c^{\mathrm{loc}}$ only"),
         ("c_act only", r"$c^{\mathrm{act}}$ only"), ("c_orc only", r"$c^{\mathrm{orc}}$ only"), ("accept all", "Accept all")]
keys = [a for a, b in order][::-1]; labels = [b for a, b in order][::-1]
a0 = [FD["A0"][k]["kappa"] for k in keys]; un = [FD["unique"][k]["kappa"] for k in keys]
ci = {k: (T4.get(k) or {}).get("kappa_cluster_ci") for k in keys}
plt.rcParams.update({"font.size": 12})
fig, ax = plt.subplots(figsize=(7.0, 4.3), dpi=600)
y = np.arange(len(keys)); h = 0.38
ax.barh(y + h / 2, a0, h, color="0.25", label="A0 (21 rated steps)")
ax.barh(y - h / 2, un, h, color="0.75", edgecolor="0.25", linewidth=0.6, label="57 unique steps")
for i, k in enumerate(keys):
    if ci[k]:
        ax.errorbar(un[i], y[i] - h / 2, xerr=[[un[i] - ci[k][0]], [ci[k][1] - un[i]]], fmt="none", ecolor="black", elinewidth=1.0, capsize=3)
for i in range(len(keys)):
    ax.text(max(a0[i], 0) + 0.03, y[i] + h / 2, f"{a0[i]:.2f}", va="center", fontsize=10.5)
    x = max(un[i], 0) if not ci[keys[i]] else max(ci[keys[i]][1], 0)
    ax.text(x + 0.03, y[i] - h / 2, f"{un[i]:.2f}", va="center", fontsize=10.5)
ax.axvline(0, color="0.3", linewidth=0.8)
ax.set_yticks(y); ax.set_yticklabels(labels); ax.set_xlim(-0.3, 1.25)
ax.set_xlabel("Cohen's κ with the raters' majority decision")
ax.legend(loc="lower right", fontsize=10.5, frameon=False)
plt.tight_layout(); plt.savefig(os.path.join(HERE, "fig2_gate_v2.png"), dpi=600); plt.close()

json.dump(OUT, open(OUTP, "w"), indent=1, default=str)
print(json.dumps(OUT, indent=1, default=str))
