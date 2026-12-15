"""Additional analyses for the revision of November 2026 (audit of 14 Nov 2026). Read-only on logs and ratings.

Run from the package root:  python3 reanalysis/audit_nov2026.py . reanalysis/audit_nov2026.json

1. Table III with numerators and Wilson 95% intervals (unit: scenario, n = 17).
2. Sensitivity of the human reference to the aggregation rule: absolute majority (as in the manuscript),
   majority of accept vs not accept, unanimity, any-accept, each rater alone, and raters 1+2 only. For each rule:
   the gate on A0 and on the 57 unique steps, and the correct-oracle endpoint of Table III.
3. Scenario-cluster bootstrap intervals for step-level proportions on the 57 unique steps.
4. How well each confidence signal ranks the steps the majority accepted (AUROC with ties) and its value distribution.
5. Possible evaluation contamination: which runs cite the baseline trace of S-AUTH-03, and what the agent did on S-AUTH-03.
Nothing is simulated except the bootstrap resampling (seed fixed).
"""
import sys, json, csv, glob, collections, runpy, io, contextlib
import numpy as np
from statsmodels.stats.proportion import proportion_confint

ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
OUTP = sys.argv[2] if len(sys.argv) > 2 else f"{ROOT}/reanalysis/audit_nov2026.json"
RV, RUNS = f"{ROOT}/raqa/review", f"{ROOT}/raqa/runs"
TAU = 0.8
OUT = {}
wil = lambda k, n: [round(100 * x, 1) for x in proportion_confint(k, n, method="wilson")] if n else None
cp = lambda k, n: [round(100 * x, 1) for x in proportion_confint(k, n, method="beta")] if n else None

key = json.load(open(f"{RV}/KEY-jangan-dibagikan.json"))
gt = json.load(open(f"{ROOT}/scenarios/ground-truth.json"))["expected"]
cat = {s["id"]: s for s in json.load(open(f"{ROOT}/scenarios/catalog.json"))["scenarios"]}
RAT = ("R1", "R2", "R3")
ST = {k: {r["item_id"]: r for r in csv.DictReader(open(f"{RV}/step-ratings-{k}.csv", encoding="utf-8-sig"))} for k in RAT}
SR = {k: {r["item_id"]: r for r in csv.DictReader(open(f"{RV}/scenario-ratings-{k}.csv", encoding="utf-8-sig"))} for k in RAT}
nz = lambda v: (v or "").strip().lower() or None


def dec(k, i): return nz(ST[k][i]["R3_decision_accept_edit_reject"]) if i in ST[k] else None
def rel(k, i): return nz(ST[k][i]["R1_relevance_0_1_2"]) if i in ST[k] else None
def cor(k, i): return nz(ST[k][i]["R2_correct_yes_no_unsure"]) if i in ST[k] else None


def majority(v):
    v = [x for x in v if x is not None]
    if not v: return None
    c = collections.Counter(v); b = max(c.values()); t = [x for x in c if c[x] == b]
    return t[0] if len(t) == 1 and b > len(v) / 2 else None


# ---- aggregation rules: each maps the three raters' values of one item to a value (None = no reference) ----
def r_single(k): return lambda vals: vals[RAT.index(k)]
def r_unanimous(vals): return vals[0] if len(set(vals)) == 1 and vals[0] is not None else None
def r_pair12(vals): return vals[0] if vals[0] == vals[1] and vals[0] is not None else None
RULES = {
    "majority (manuscript)": majority,
    "unanimous": r_unanimous,
    "R1 only": r_single("R1"), "R2 only": r_single("R2"), "R3 only": r_single("R3"),
    "R1 and R2 agree": r_pair12,
}
# accept decision under binary rules that never exclude an item
BIN_RULES = {
    "majority of accept vs not accept": lambda vals: sum(v == "accept" for v in vals) >= 2,
    "unanimous accept": lambda vals: all(v == "accept" for v in vals),
    "any rater accepts": lambda vals: any(v == "accept" for v in vals),
}

# ---- steps, scores, unique items (same construction as gate_irr_reanalysis.py) ----
traces = {}
for lab in key["labels"]:
    for s in json.load(open(f"{RUNS}/{lab}/results.json")):
        for k, t in enumerate(s["trace"], 1):
            traces[(lab, s["id"], k)] = t
# Self-referential check, as in raqa/src/agent.js (score()): an attribute check whose expected value is the attribute name.
# The earlier version inferred it from the logged scores (c_t = 0 with all three scores positive), which missed a step whose
# action score was 0 (L067, A2). The step type, attribute and value are in every logged trace, so the rule is applied directly.
def is_selfref(t):
    return (t.get("type") == "expectAttribute" and bool(t.get("attribute")) and bool(t.get("value"))
            and str(t["value"]).strip().lower() == str(t["attribute"]).strip().lower())

occ = []
for it in key["steps"]:
    for o in it["occurrences"]:
        t = traces[(o["label"], it["scenarioId"], o["stepIndex"])]; sc = t["scores"]
        selfref = is_selfref(t)
        occ.append(dict(item=it["itemId"], cfg=o["configId"], scen=it["scenarioId"], c_act=sc["c_act"], c_loc=sc["c_loc"],
                        c_orc=sc["c_orc"], c_t=sc["c_t"], selfref=selfref))
by_item = collections.defaultdict(list)
for o in occ:
    if o["cfg"] != "A1": by_item[o["item"]].append(o)
uniq = [v[0] for v in by_item.values()]
a0 = [o for o in occ if o["cfg"] == "A0"]
GATES = {"full gate": lambda x: x["c_t"], "self-referential rule only": lambda x: 0 if x["selfref"] else 1,
         "three signals without the rule": lambda x: min(x["c_act"], x["c_loc"], x["c_orc"])}


def gate_eval(rows, ok, f):
    """ok: item -> True (accepted by the reference) / False / None (no reference). Positive = not accepted."""
    r = [x for x in rows if ok.get(x["item"]) is not None]
    auto = [f(x) >= TAU for x in r]; h = [ok[x["item"]] for x in r]
    tp = sum((not a) and (not y) for a, y in zip(auto, h)); fn = sum(a and (not y) for a, y in zip(auto, h))
    fp = sum((not a) and y for a, y in zip(auto, h)); tn = sum(a and y for a, y in zip(auto, h)); n = len(r)
    if n == 0: return None
    po = (tp + tn) / n; pe = ((tp + fp) / n) * ((tp + fn) / n) + ((tn + fn) / n) * ((tn + fp) / n)
    return dict(n=n, kappa=None if pe == 1 else round((po - pe) / (1 - pe), 3), not_accepted=tp + fn,
                esc_recall=f"{tp}/{tp + fn}", auto_err=f"{fn}/{tn + fn}", auto_err_cp=cp(fn, tn + fn), tp=tp, fn=fn, fp=fp, tn=tn)


def ok_from_rule(rule):
    out = {}
    for it in key["steps"]:
        v = rule([dec(k, it["itemId"]) for k in RAT])
        out[it["itemId"]] = None if v is None else (v == "accept")
    return out


sens = {}
for name, rule in RULES.items():
    ok = ok_from_rule(rule)
    sens[name] = {"A0": {g: gate_eval(a0, ok, f) for g, f in GATES.items()},
                  "unique57": {g: gate_eval(uniq, ok, f) for g, f in GATES.items()},
                  "selfref_unique_accepted": f"{sum(ok.get(o['item']) is True for o in uniq if o['selfref'])}/"
                                             f"{sum(ok.get(o['item']) is not None for o in uniq if o['selfref'])}"}
for name, rule in BIN_RULES.items():
    ok = {it["itemId"]: rule([dec(k, it["itemId"]) for k in RAT]) for it in key["steps"]}
    sens[name] = {"A0": {g: gate_eval(a0, ok, f) for g, f in GATES.items()},
                  "unique57": {g: gate_eval(uniq, ok, f) for g, f in GATES.items()},
                  "selfref_unique_accepted": f"{sum(ok[o['item']] for o in uniq if o['selfref'])}/{sum(1 for o in uniq if o['selfref'])}"}
OUT["rater_sensitivity_gate"] = sens
OUT["per_rater_accepted_steps"] = {k: sum(dec(k, it["itemId"]) == "accept" for it in key["steps"]) for k in RAT}
OUT["n_unique_selfref"] = sum(o["selfref"] for o in uniq)

# ---- Table III: counts, Wilson intervals, and the correct-oracle endpoint under each aggregation rule ----
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    g = runpy.run_path(f"{ROOT}/reanalysis/endpoints_and_trace.py", run_name="endpoints")  # same rule as the manuscript
tot = g["tot"]
OUT["table_iii"] = {c: {m: dict(k=v, n=17, pct=round(100 * v / 17, 1), wilson95=wil(v, 17)) for m, v in d.items()} for c, d in sorted(tot.items())}

stepitem = {(o["label"], it["scenarioId"], o["stepIndex"]): it["itemId"] for it in key["steps"] for o in it["occurrences"]}


def endpoint(rule, crit_rule):
    """correct-oracle endpoint per configuration with the given aggregation rule (scenario-level count of 17)."""
    res = collections.Counter()
    for lab in key["labels"]:
        cfg = lab.split("-")[1]
        for r in json.load(open(f"{RUNS}/{lab}/results.json")):
            sid = r["id"]; exp = gt.get(sid, "PASS"); crit = cat[sid]["acceptance_criteria"]
            if exp == "PASS":
                it = [x for x in key["scenarios"] if x["scenarioId"] == sid and any(y["label"] == lab for y in x["runs"])]
                covered = []
                if it:
                    sets = [set(int(x) for x in str(SR[k][it[0]["itemId"]]["covered_criteria_numbers"]).replace(",", " ").split()
                                if x.strip().isdigit()) for k in RAT]
                    covered = [j for j in range(1, len(crit) + 1) if crit_rule([j in z for z in sets])]
                res[cfg] += int(bool(r["done"] and covered))
            else:
                fa = [(i, s) for i, s in enumerate(r["trace"], 1) if s["type"].startswith("expect") and s.get("executionFailed")]
                if r["verdict"] == "FAIL" and fa:
                    iid = stepitem.get((lab, sid, fa[0][0]))
                    rv = rule([rel(k, iid) for k in RAT]) if iid else None
                    cv = rule([cor(k, iid) for k in RAT]) if iid else None
                    res[cfg] += int(rv == "2" and cv == "yes")
    return {c: res[c] for c in sorted({l.split('-')[1] for l in key["labels"]})}


CRIT = {"majority (manuscript)": lambda v: sum(v) >= 2, "unanimous": lambda v: all(v),
        "R1 only": lambda v: v[0], "R2 only": lambda v: v[1], "R3 only": lambda v: v[2], "R1 and R2 agree": lambda v: v[0] and v[1]}
OUT["table_iii_correct_oracle_by_rule"] = {n: endpoint(RULES[n], CRIT[n]) for n in RULES}

# ---- scenario-cluster bootstrap on the 57 unique steps ----
okm = ok_from_rule(majority)
rows = [o for o in uniq if okm.get(o["item"]) is not None]
relm = {it["itemId"]: majority([rel(k, it["itemId"]) for k in RAT]) for it in key["steps"]}
scen = sorted({o["scen"] for o in rows}); rng = np.random.default_rng(2026)


def props(rs):
    auto = [o for o in rs if o["c_t"] >= TAU]; na = [o for o in rs if not okm[o["item"]]]
    return dict(auto_err=None if not auto else sum(not okm[o["item"]] for o in auto) / len(auto),
                esc_recall=None if not na else sum(o["c_t"] < TAU for o in na) / len(na),
                coverage=len(auto) / len(rs) if rs else None)
pt = props(rows); bs = collections.defaultdict(list)
for _ in range(2000):
    pick = rng.choice(scen, len(scen), replace=True)
    rs = [o for s in pick for o in rows if o["scen"] == s]
    for k, v in props(rs).items():
        if v is not None: bs[k].append(v)
OUT["cluster_bootstrap_unique57"] = {"n_steps": len(rows), "n_scenarios": len(scen),
                                     **{k: dict(point=round(100 * pt[k], 1), ci95=[round(100 * x, 1) for x in np.percentile(bs[k], [2.5, 97.5])])
                                        for k in pt}}
# irrelevant or tautological share (relevance majority 0) on all unique rated steps of the five retrieval configurations
rr = [o for o in uniq if relm.get(o["item"]) is not None]
irr = lambda rs: sum(relm[o["item"]] == "0" for o in rs) / len(rs)
sc2 = sorted({o["scen"] for o in rr}); b2 = []
for _ in range(2000):
    pick = rng.choice(sc2, len(sc2), replace=True); rs = [o for s in pick for o in rr if o["scen"] == s]
    if rs: b2.append(irr(rs))
OUT["irrelevant_share_unique"] = dict(k=sum(relm[o["item"]] == "0" for o in rr), n=len(rr), point=round(100 * irr(rr), 1),
                                      wilson95=wil(sum(relm[o["item"]] == "0" for o in rr), len(rr)),
                                      cluster95=[round(100 * x, 1) for x in np.percentile(b2, [2.5, 97.5])])

# ---- signal distributions and AUROC (positive = accepted by majority) ----
def auroc(scores, labels):
    pos = [s for s, l in zip(scores, labels) if l]; neg = [s for s, l in zip(scores, labels) if not l]
    if not pos or not neg: return None
    return round(sum((p > q) + 0.5 * (p == q) for p in pos for q in neg) / (len(pos) * len(neg)), 3)
lab_ = [okm[o["item"]] for o in rows]
OUT["signals_unique57"] = {}
for name, f in {"c_act": lambda x: x["c_act"], "c_loc": lambda x: x["c_loc"], "c_orc": lambda x: x["c_orc"],
                "min of three signals": lambda x: min(x["c_act"], x["c_loc"], x["c_orc"]), "c_t (full gate)": lambda x: x["c_t"]}.items():
    v = [f(o) for o in rows]
    OUT["signals_unique57"][name] = dict(auroc=auroc(v, lab_), distinct=len(set(round(x, 3) for x in v)),
                                         values=dict(sorted(collections.Counter(round(x, 3) for x in v).items())))
nonsr = [o for o in rows if not o["selfref"]]
OUT["signals_unique57_without_selfref_steps"] = {n: auroc([f(o) for o in nonsr], [okm[o["item"]] for o in nonsr])
                                                for n, f in {"c_loc": lambda x: x["c_loc"], "min of three signals": lambda x: min(x["c_act"], x["c_loc"], x["c_orc"])}.items()}
OUT["signals_unique57_without_selfref_steps"]["n"] = len(nonsr)
OUT["signals_unique57_without_selfref_steps"]["accepted"] = sum(okm[o["item"]] for o in nonsr)

# ---- possible contamination through the baseline trace of S-AUTH-03 ----
cont = {"citations_of_baseline_trace_S-AUTH-03": [], "S-AUTH-03_by_run": {}}
for f in sorted(glob.glob(f"{RUNS}/abl*/results.json")):
    lab = f.split("/")[-2]
    for s in json.load(open(f)):
        for i, t in enumerate(s["trace"], 1):
            if any(c.startswith("baseline-runs:S-AUTH-03") for c in t.get("citedUnits") or []):
                cont["citations_of_baseline_trace_S-AUTH-03"].append(f"{lab} {s['id']} step {i}")
        if s["id"] == "S-AUTH-03":
            cont["S-AUTH-03_by_run"][lab] = dict(verdict=s["verdict"], steps=s["steps"],
                                                 first_step=(s["trace"][0]["type"], s["trace"][0].get("name"), s["trace"][0].get("attribute"),
                                                             s["trace"][0].get("value"), s["trace"][0]["gate"]) if s["trace"] else None,
                                                 cited=s["trace"][0].get("citedUnits") if s["trace"] else None)
cont["note"] = "Only cited units are logged; the five retrieved units per step are not stored."
OUT["contamination_S-AUTH-03"] = cont

json.dump(OUT, open(OUTP, "w"), indent=1, default=str)
print(json.dumps({k: OUT[k] for k in ("table_iii", "per_rater_accepted_steps", "table_iii_correct_oracle_by_rule",
                                      "cluster_bootstrap_unique57", "irrelevant_share_unique", "signals_unique57_without_selfref_steps")}, indent=1))
for n, d in sens.items():
    print(f"{n:34s} A0 full κ={d['A0']['full gate']['kappa']} (n={d['A0']['full gate']['n']}, err {d['A0']['full gate']['auto_err']}) | "
          f"57: full κ={d['unique57']['full gate']['kappa']} err {d['unique57']['full gate']['auto_err']} n={d['unique57']['full gate']['n']} | "
          f"rule κ={d['unique57']['self-referential rule only']['kappa']} | 3 signals κ={d['unique57']['three signals without the rule']['kappa']} | selfref accepted {d['selfref_unique_accepted']}")
