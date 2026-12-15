"""Analisis eksperimen revisi JUITA (Des 2026), sesuai pra-registrasi raqa/PRAREG-REVISI-DES2026.md bagian G dan E.
Ditulis SEBELUM run revisi dan penilaian baru.

Bagian 1 (hanya log run):   lengan R-* per ulangan dan gabungan, alasan berhenti, eskalasi, FAIL palsu, variabilitas,
                            pembanding A1 asli, dan kandidat deteksi fault.
Bagian 2 (butuh penilaian): mayoritas tiga penilai baru (N1..N3), galat penerimaan otomatis, endpoint correct-oracle,
                            completion check vs penilai, deteksi fault terkonfirmasi, reliabilitas, kesesuaian dengan
                            penilaian asli, langkah 8B, dan endpoint setelah adjudikasi (bila review-rev/adjudication.csv ada).

Tambahan 14 Des 2026 (deviasi, lihat raqa/HASIL-HITL-ABLASI.md bagian 5):
  --substitute revb        analisis tambahan: lengan yang diulang memakai run revb, lainnya tetap rev
  --scenario-raters N1,N3  analisis tambahan post hoc: lembar skenario hanya dari kode ini (pasangan identik dihitung sekali)
Penilaian dibaca dari review-rev/ (batch 2), review-rev-batch1/ (batch 1) dan review-rev-fault/ (lembar fault).

Jalankan dari akar repo:  python3 -I reanalysis/revision_runs_analysis.py [--root .] [--runs DIR] [--rev DIR]
Keluaran: reanalysis/revision_runs_analysis.json (ditimpa setiap jalan; angka naskah dikutip dari berkas ini).
"""
import argparse, collections, csv, json, os, re
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("--root", default=".")
ap.add_argument("--runs", default=None)
ap.add_argument("--rev", default=None)
ap.add_argument("--out", default=None)
ap.add_argument("--substitute", default=None)
ap.add_argument("--scenario-raters", default=None)
A = ap.parse_args()
ROOT = A.root
RUNS = A.runs or os.path.join(ROOT, "raqa", "runs")
REV = A.rev or os.path.join(ROOT, "raqa", "review-rev")
SUFFIX = (f"_{A.substitute}" if A.substitute else "") + ("_scen-" + A.scenario_raters.replace(",", "") if A.scenario_raters else "")
OUTF = A.out or os.path.join(ROOT, "reanalysis", f"revision_runs_analysis{SUFFIX}.json")
REV1, REVF = REV + "-batch1", REV + "-fault"
ARMS = ["R-FULL", "R-RULE", "R-RAND", "R-NONE", "R-PLANNER", "R-CHECK", "R-A1N"]
GATE_ARMS, STOP_ARMS = ["R-FULL", "R-RULE", "R-RAND", "R-NONE"], ["R-FULL", "R-PLANNER", "R-CHECK"]
B, SEED = 10_000, 2026

gt = json.load(open(os.path.join(ROOT, "scenarios", "ground-truth.json")))["expected"]
cat = {s["id"]: s for s in json.load(open(os.path.join(ROOT, "scenarios", "catalog.json")))["scenarios"]}
prereg = list(json.load(open(os.path.join(ROOT, "scenarios", "prereg-ablation.json")))["in"])
load = lambda lab: json.load(open(os.path.join(RUNS, lab, "results.json")))
exists = lambda lab: os.path.exists(os.path.join(RUNS, lab, "results.json"))
OUT = {"note": "Pra-registrasi raqa/PRAREG-REVISI-DES2026.md. Run 4B/8B lama = uji ketahanan TIDAK dipra-registrasi.",
       "part1_runs": {}, "part2_ratings": None}

reps = sorted({int(m.group(1)) for d in os.listdir(RUNS) for m in [re.match(r"^rev-r(\d+)-R-", d)] if m})
def lab_of(arm, k):
    alt = f"{A.substitute}-r{k}-{arm}" if A.substitute else None
    return alt if alt and exists(alt) else f"rev-r{k}-{arm}"
runs = {(arm, k): load(lab_of(arm, k)) for arm in ARMS for k in reps if exists(lab_of(arm, k))}
OUT["labels_used"] = sorted(lab_of(arm, k) for arm, k in runs)

# ------------------------------------------------------------------ Bagian 1: log run
def first_fail(r):
    s = next((x for x in r["trace"] if x.get("executionFailed")), {})
    return dict(step=r["trace"].index(s) + 1 if s else None, type=s.get("type"), role=s.get("role"), name=s.get("name"),
                attribute=s.get("attribute"), value=s.get("value"), self_referential=bool(s.get("selfReferential")))
def run_stats(res):
    st = [s for r in res for s in r["trace"]]
    must = [r for r in res if gt.get(r["id"], "PASS") == "PASS"]
    infra = sum(bool(r.get("infraError")) for r in res)
    return dict(
        scenarios=len(res), infra_errors=infra, assessable=len(res) - infra,
        automatic_pass=sum(bool(r["done"]) for r in res),
        verdicts=dict(collections.Counter(r["verdict"] for r in res)),
        stop_reasons=dict(collections.Counter(r.get("stopReason") or "none" for r in res)),
        llm_steps=len(st), auto=sum(s["gate"] == "auto" for s in st), escalated_by_rule=sum(s["gate"] == "reviewer" for s in st),
        audited=sum(s["gate"] == "audit" for s in st), rejected=sum(not s["accepted"] for s in st),
        self_ref_proposed=sum(bool(s.get("selfReferential")) for s in st),
        self_ref_auto_accepted=sum(bool(s.get("selfReferential")) and s["gate"] == "auto" for s in st),
        self_ref_executed_and_failed=sum(bool(s.get("selfReferential")) and bool(s.get("executionFailed")) for s in st),
        false_fail_must_pass=sum(r["verdict"] == "FAIL" for r in must),
        must_pass_assessable=sum(not r.get("infraError") for r in must),  # penyebut false FAIL (tanpa error infrastruktur)
        s_auth_03_fail=sum(r["verdict"] == "FAIL" for r in res if r["id"] == "S-AUTH-03"),
        completion_checks=sum(len(r.get("checks") or []) for r in res),
        completion_checks_covered=sum(bool(c.get("covered")) for r in res for c in (r.get("checks") or [])),
        # langkah gagal pertama pada setiap FAIL S-AUTH-03 (naskah revisi: tidak ada yang mencapai cacat login)
        s_auth_03_fail_first_failing_step=[first_fail(r) for r in res if r["id"] == "S-AUTH-03" and r["verdict"] == "FAIL"],
    )

for arm in ARMS:
    ks = [k for k in reps if (arm, k) in runs]
    if not ks: continue
    per = {k: run_stats(runs[(arm, k)]) for k in ks}
    pooled = run_stats([r for k in ks for r in runs[(arm, k)]])
    outc = {sid: [next(r for r in runs[(arm, k)] if r["id"] == sid)["verdict"] for k in ks] for sid in prereg}
    assess = {sid: v for sid, v in outc.items() if all(not next(r for r in runs[(arm, k)] if r["id"] == sid).get("infraError") for k in ks)}
    done = [per[k]["automatic_pass"] for k in ks]
    OUT["part1_runs"][arm] = dict(reps=ks, per_rep=per, pooled=pooled,
        variability=dict(automatic_pass_per_rep=done, range=max(done) - min(done),
                         scenarios_same_verdict_all_reps=f"{sum(len(set(v)) == 1 for v in assess.values())}/{len(assess)}"))

# pembanding A1 asli (run 4B yang ada), untuk G.3
OUT["part1_runs"]["A1_original_4B"] = {lab: run_stats(load(lab)) for lab in ["abl-A1", "abl4b-r2-A1", "abl4b-r3-A1"] if exists(lab)}

# kandidat deteksi fault (bagian E)
clean_fail = {r["id"] for k in reps if ("R-FULL", k) in runs for r in runs[("R-FULL", k)] if r["verdict"] == "FAIL"}
fault_labels = sorted(d for d in os.listdir(RUNS) if re.match(r"^revfault-F\d{2}-r\d+-R-FULL$", d) and exists(d))
cand = collections.defaultdict(dict)
for lab in fault_labels:
    fid, k = re.match(r"^revfault-(F\d{2})-r(\d+)-", lab).groups()
    res = load(lab)
    cand[fid][int(k)] = dict(candidates=sorted(r["id"] for r in res if r["verdict"] == "FAIL" and r["id"] not in clean_fail),
                             infra_errors=sum(bool(r.get("infraError")) for r in res))
IN_SCOPE = ["F01", "F07", "F14"]
OUT["part1_runs"]["faults"] = dict(clean_reference_fail_scenarios=sorted(clean_fail), in_scope=IN_SCOPE, per_fault=cand,
    faults_with_candidate_in_ge2_reps=sorted(f for f, d in cand.items() if sum(bool(v["candidates"]) for v in d.values()) >= 2))

# ------------------------------------------------------------------ Bagian 2: penilaian baru
def read(p):
    with open(p, encoding="utf-8-sig") as f: return {r["item_id"]: r for r in csv.DictReader(f)}
def maj(vals):
    v = [x for x in vals if x not in (None, "", "unsure")]
    if not v: return None
    c = collections.Counter(v); b = max(c.values()); t = [k for k in c if c[k] == b]
    return t[0] if len(t) == 1 and b > len(v) / 2 else None
# Berkas berkode ini tidak dipakai (deviasi 15 Desember 2026).
EXCLUDED = {"N3": "diisi oleh orang yang sama dengan N1; yang dipakai berkas pertama (N1)"}
def vote(vals):
    """Label dari penilai baru: dua penilai harus sama (bukan kosong/unsure); tiga penilai memakai mayoritas."""
    vals = list(vals)
    if len(vals) == 2: return vals[0] if vals[0] == vals[1] and vals[0] not in (None, "", "unsure") else None
    return maj(vals)
def boot_diff(pairs, B=B, seed=SEED):
    """pairs: {scenario: [(x_full, x_other), ...]} -> selisih rerata (full - other) dan CI bootstrap klaster skenario."""
    sc = sorted(pairs); rng = np.random.default_rng(seed)
    est = np.mean([a - b for s in sc for a, b in pairs[s]])
    bs = []
    for _ in range(B):
        pick = rng.choice(sc, len(sc))
        d = [a - b for s in pick for a, b in pairs[s]]
        bs.append(np.mean(d))
    lo, hi = np.percentile(bs, [2.5, 97.5])
    return dict(diff_pp=round(100 * est, 1), ci95_pp=[round(100 * lo, 1), round(100 * hi, 1)], n_pairs=sum(len(v) for v in pairs.values()))


# ------------------------------------------------------------------ Adjudikasi (pra-registrasi F.5)
def write_csv_once(path, header, rows):
    """Lembar adjudikasi ditulis sekali; yang sudah ada tidak ditimpa (bisa sudah dikirim ke adjudikator)."""
    if os.path.exists(path): return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(rows)
    return True
def anon(vals, salt):
    """Penilaian tanpa kode penilai, urutan diacak deterministik per item."""
    # deterministik per item (hash() Python berbeda antar-proses, jadi tidak dipakai)
    order = np.random.default_rng(sum(map(ord, salt)) + SEED).permutation(len(vals))
    return " | ".join(f"{'ABC'[j]}: {vals[i] or '(kosong)'}" for j, i in enumerate(order))
def disputed_sets(key_steps, key_scen, ST_, SR_, codes_, labels, results_of, step_item):
    """Item yang dapat mengubah endpoint correct-oracle: (a) skrip run must-PASS yang selesai dengan cakupan tidak bulat;
    (b) assertion gagal pertama pada run S-AUTH-03 (ground truth FAIL) yang berakhir FAIL, relevansi/kebenaran tidak bulat."""
    sc, st = set(), set()
    scen_by = {(r["label"], it["scenarioId"]): it for it in key_scen for r in it["runs"]}
    for lab in labels:
        for r in results_of(lab):
            sid = r["id"]
            if gt.get(sid, "PASS") == "PASS" and r["done"]:
                it = scen_by.get((lab, sid))
                if not it: continue
                sets = [set(int(x) for x in re.split(r"[,\s]+", (SR_[c].get(it["itemId"], {}).get("covered_criteria_numbers") or "")) if x.isdigit()) for c in codes_]
                if any(len({(j + 1 in z) for z in sets}) > 1 for j in range(len(cat[sid]["acceptance_criteria"]))): sc.add(it["itemId"])
            if gt.get(sid) == "FAIL" and r["verdict"] == "FAIL":
                fa = [i for i, x in enumerate(r["trace"], 1) if x.get("executionFailed")]
                iid = step_item.get((lab, sid, fa[0])) if fa else None
                if iid:
                    rel = {(ST_[c].get(iid, {}).get("R1_relevance_0_1_2") or "").strip() for c in codes_}
                    cor = {(ST_[c].get(iid, {}).get("R2_correct_yes_no_unsure") or "").strip().lower() for c in codes_}
                    if len(rel) > 1 or len(cor) > 1: st.add(iid)
    return sorted(sc), sorted(st)
ADJ_HEADER = ["item_id", "kind", "goal", "acceptance_criteria", "content", "ratings_anonymized",
              "covered_criteria_numbers", "R1_relevance_0_1_2", "R2_correct_yes_no_unsure", "reason"]

# (i) penilaian asli -- himpunan dipra-registrasi: S004-S007, S020, S021, L036
def read0(p):
    with open(p, encoding="utf-8-sig") as f: return {r["item_id"]: r for r in csv.DictReader(f)}
OK_ = json.load(open(os.path.join(ROOT, "raqa", "review", "KEY-jangan-dibagikan.json")))
OST_ = {k: read0(os.path.join(ROOT, "raqa", "review", f"step-ratings-{k}.csv")) for k in ("R1", "R2", "R3")}
OSR_ = {k: read0(os.path.join(ROOT, "raqa", "review", f"scenario-ratings-{k}.csv")) for k in ("R1", "R2", "R3")}
OSHEET_ST = read0(os.path.join(ROOT, "raqa", "review", "step-sheet.csv"))
OSHEET_SC = read0(os.path.join(ROOT, "raqa", "review", "scenario-sheet.csv"))
old_step_item = {(o["label"], it["scenarioId"], o["stepIndex"]): it["itemId"] for it in OK_["steps"] for o in it["occurrences"]}
o_sc, o_st = disputed_sets(OK_["steps"], OK_["scenarios"], OST_, OSR_, ("R1", "R2", "R3"), OK_["labels"],
                           lambda lab: json.load(open(os.path.join(ROOT, "raqa", "runs", lab, "results.json"))), old_step_item)
PREREG_ORIG = (["S004", "S005", "S006", "S007", "S020", "S021"], ["L036"])
assert (o_sc, o_st) == PREREG_ORIG, f"himpunan adjudikasi asli berubah: {(o_sc, o_st)} != {PREREG_ORIG}"
rows = []
for iid in o_sc:
    r = OSHEET_SC[iid]
    rows.append([iid, "scenario", r["goal"], r["acceptance_criteria"], r["asserted_steps"],
                 anon([OSR_[k][iid]["covered_criteria_numbers"] for k in OSR_], iid), "", "", "", ""])
for iid in o_st:
    r = OSHEET_ST[iid]
    rows.append([iid, "step", r["goal"], r["acceptance_criteria"], r["proposed_step"],
                 anon([f"relevance {OST_[k][iid]['R1_relevance_0_1_2']}, correct {OST_[k][iid]['R2_correct_yes_no_unsure']}" for k in OST_], iid), "", "", "", ""])
write_csv_once(os.path.join(REV, "adjudication-sheet-original.csv"), ADJ_HEADER, rows)
OUT["adjudication_original"] = {"set": {"scenario_items": o_sc, "step_items": o_st}}
adj0f = os.path.join(REV, "adjudication-original.csv")
if os.path.exists(adj0f):
    AD0 = read0(adj0f); tab = {}
    smaj = lambda v: (lambda c: (lambda b: [k for k in c if c[k] == b])(max(c.values())) if c else [])(collections.Counter(x for x in v if x))
    for lab in OK_["labels"]:
        cfg = lab.split("-")[1]; t = tab.setdefault(cfg, collections.Counter())
        for r in json.load(open(os.path.join(ROOT, "raqa", "runs", lab, "results.json"))):
            sid = r["id"]; crit = cat[sid]["acceptance_criteria"]
            it = [x for x in OK_["scenarios"] if x["scenarioId"] == sid and any(y["label"] == lab for y in x["runs"])]
            cov = None
            if it:
                iid = it[0]["itemId"]
                if iid in AD0 and AD0[iid]["covered_criteria_numbers"].strip() != "":
                    cov = [int(x) for x in re.split(r"[,\s]+", AD0[iid]["covered_criteria_numbers"].strip()) if x.isdigit()]
                else:
                    sets = [set(int(x) for x in re.split(r"[,\s]+", OSR_[k][iid]["covered_criteria_numbers"]) if x.isdigit()) for k in OSR_]
                    cov = [j + 1 for j in range(len(crit)) if sum(j + 1 in z for z in sets) >= 2]
            if gt.get(sid, "PASS") == "PASS":
                pre = bool(r["done"] and cov); full = bool(r["done"] and cov is not None and len(cov) == len(crit)); strict = pre
            else:
                fa = [i for i, x in enumerate(r["trace"], 1) if x.get("executionFailed")]
                iid = old_step_item.get((lab, sid, fa[0])) if (fa and r["verdict"] == "FAIL") else None
                mj = lambda c_: (lambda v: v[0] if len(v) == 1 else None)(smaj([(OST_[k][iid][c_] or "").strip().lower() for k in OST_])) if iid else None
                rel = (AD0[iid]["R1_relevance_0_1_2"].strip() if iid in AD0 and AD0[iid]["R1_relevance_0_1_2"].strip() else mj("R1_relevance_0_1_2")) if iid else None
                cor = (AD0[iid]["R2_correct_yes_no_unsure"].strip().lower() if iid in AD0 and AD0[iid]["R2_correct_yes_no_unsure"].strip() else mj("R2_correct_yes_no_unsure")) if iid else None
                pre = rel == "2"; strict = bool(pre and cor == "yes"); full = False
            t["pre_registered"] += int(pre); t["correct_oracle"] += int(strict); t["all_criteria"] += int(full)
    OUT["adjudication_original"]["adjudicator"] = "penulis pertama (tidak independen)"
    OUT["adjudication_original"]["table_iii_majority_plus_adjudication"] = {c: {m: f"{v[m]}/17" for m in ("pre_registered", "correct_oracle", "all_criteria")} for c, v in sorted(tab.items())}

keyf = os.path.join(REV, "KEY-jangan-dibagikan.json")
def merged(kind, c):
    """Gabungan baris penilaian kode c dari semua batch."""
    out = {}
    for d in (REV1, REV, REVF):
        p = os.path.join(d, "ratings", f"{kind}-ratings-{c}.csv")
        if os.path.exists(p): out.update(read(p))
    return out
codes = sorted({m.group(1) for d in (REV1, REV) if os.path.isdir(os.path.join(d, "ratings")) for f in os.listdir(os.path.join(d, "ratings"))
                for m in [re.match(r"^step-ratings-(N\d)\.csv$", f)] if m and m.group(1) not in EXCLUDED})
key = json.load(open(keyf)) if os.path.exists(keyf) else None
missing = {}
if key:
    for c in codes:
        n = sum(i["itemId"] not in merged("step", c) for i in key["steps"]) + sum(i["itemId"] not in merged("scenario", c) for i in key["scenarios"])
        if n: missing[c] = n
if key and len(codes) >= 2 and not missing:
    ST = {c: merged("step", c) for c in codes}
    SR = {c: merged("scenario", c) for c in codes}
    SCODES = A.scenario_raters.split(",") if A.scenario_raters else codes
    assert not set(SCODES) & set(EXCLUDED), f"penilai dikeluarkan: {EXCLUDED}"
    fkeyf = os.path.join(REVF, "KEY-jangan-dibagikan.json")
    key["faultCandidates"] = json.load(open(fkeyf))["faultCandidates"] if os.path.exists(fkeyf) else key.get("faultCandidates", [])
    FR = {c: merged("fault", c) for c in codes}
    FR = {c: v for c, v in FR.items() if v}
    adjf = os.path.join(REV, "adjudication-new.csv")
    # Adjudikator yang ada adalah penulis pertama; dengan dua penilai suaranya tidak dipakai.
    ADJ = read(adjf) if len(codes) >= 3 and os.path.exists(adjf) else {}
    col = lambda T, iid, c: (T[iid][c] or "").strip().lower() if iid in T else ""
    sdec = {it["itemId"]: vote([col(ST[c], it["itemId"], "R3_decision_accept_edit_reject") for c in codes]) for it in key["steps"]}
    srel = {it["itemId"]: vote([col(ST[c], it["itemId"], "R1_relevance_0_1_2") for c in codes]) for it in key["steps"]}
    scor = {it["itemId"]: vote([col(ST[c], it["itemId"], "R2_correct_yes_no_unsure") for c in codes]) for it in key["steps"]}
    occ = {(o["label"], it["scenarioId"], o["stepIndex"]): it["itemId"] for it in key["steps"] for o in it["occurrences"]}
    scen_of = {(r["label"], it["scenarioId"]): it for it in key["scenarios"] for r in it["runs"]}

    def covered(lab, sid, adjudicated=False):
        it = scen_of.get((lab, sid))
        if not it: return None
        if adjudicated and it["itemId"] in ADJ and ADJ[it["itemId"]].get("covered_criteria_numbers", "").strip() != "":
            return sorted(int(x) for x in re.split(r"[,\s]+", ADJ[it["itemId"]]["covered_criteria_numbers"].strip()) if x.isdigit() and int(x) > 0)
        sets = [set(int(x) for x in re.split(r"[,\s]+", col(SR[c], it["itemId"], "covered_criteria_numbers")) if x.isdigit()) for c in SCODES]
        return [j + 1 for j in range(it["nCriteria"]) if sum(j + 1 in z for z in sets) >= 2]

    def endpoints(lab, r, adjudicated=False):
        """Definisi sama dengan reanalysis/endpoints_and_trace.py."""
        sid = r["id"]; crit = cat[sid]["acceptance_criteria"]
        cov = covered(lab, sid, adjudicated)
        if gt.get(sid, "PASS") == "PASS":
            pre = bool(r["done"] and cov)
            return dict(pre_registered=pre, correct_oracle=pre, all_criteria=bool(r["done"] and cov is not None and len(cov) == len(crit)))
        fa = [i for i, s in enumerate(r["trace"], 1) if s.get("executionFailed")]
        if r["verdict"] != "FAIL" or not fa: return dict(pre_registered=False, correct_oracle=False, all_criteria=False)
        iid = occ.get((lab, sid, fa[0]))
        rel, cor = srel.get(iid), scor.get(iid)
        if adjudicated and iid in ADJ:
            rel = ADJ[iid].get("R1_relevance_0_1_2", "").strip() or rel
            cor = ADJ[iid].get("R2_correct_yes_no_unsure", "").strip().lower() or cor
        pre = rel == "2"
        return dict(pre_registered=pre, correct_oracle=bool(pre and cor == "yes"), all_criteria=False)

    P2 = {"raters": codes, "excluded_raters": EXCLUDED, "scenario_raters": SCODES, "arms": {}, "comparisons": {}}
    for arm in ARMS:
        ks = [k for k in reps if (arm, k) in runs]
        if not ks: continue
        a = {"auto_accepted_steps": 0, "auto_accepted_judged": 0, "auto_accepted_not_accept": 0, "escalations": 0}
        ep = collections.Counter(); epa = collections.Counter(); n = 0
        for k in ks:
            lab = lab_of(arm, k)
            for r in runs[(arm, k)]:
                for i, s in enumerate(r["trace"], 1):
                    if s["gate"] == "auto":
                        a["auto_accepted_steps"] += 1; d = sdec.get(occ.get((lab, r["id"], i)))
                        if d: a["auto_accepted_judged"] += 1; a["auto_accepted_not_accept"] += int(d != "accept")
                    else: a["escalations"] += 1
                if r.get("infraError"): continue
                n += 1; e = endpoints(lab, r); ea = endpoints(lab, r, True)
                for m in e: ep[m] += int(e[m]); epa[m] += int(ea[m])
        a["auto_acceptance_error"] = f"{a['auto_accepted_not_accept']}/{a['auto_accepted_judged']}"
        a["endpoints_majority"] = {m: f"{ep[m]}/{n}" for m in ("pre_registered", "correct_oracle", "all_criteria")}
        a["endpoints_majority_plus_adjudication"] = {m: f"{epa[m]}/{n}" for m in ("pre_registered", "correct_oracle", "all_criteria")} if ADJ else None
        if arm == "R-CHECK":
            agree = collections.Counter()
            for k in ks:
                lab = lab_of(arm, k)
                for r in runs[(arm, k)]:
                    for chk in r.get("checks") or []:
                        it = scen_of.get((lab, r["id"]))
                        full = vote([col(SR[c], it["itemId"], "overall_full_partial_none") for c in SCODES]) if it else None
                        agree[(bool(chk["covered"]), full)] += 1
            a["completion_check_vs_raters"] = {f"check_covered={c}|raters_overall={f}": v for (c, f), v in sorted(agree.items(), key=str)}
        P2["arms"][arm] = a

    # perbandingan R-FULL vs lengan lain (selisih per skenario-ulangan, bootstrap klaster skenario)
    def per_sr(arm, metric):
        out = collections.defaultdict(dict)
        for k in reps:
            if (arm, k) not in runs: continue
            lab = lab_of(arm, k)
            for r in runs[(arm, k)]:
                if r.get("infraError"): continue
                if metric == "auto_errors":
                    v = sum(1 for i, s in enumerate(r["trace"], 1) if s["gate"] == "auto" and sdec.get(occ.get((lab, r["id"], i))) not in (None, "accept"))
                else:
                    v = int(endpoints(lab, r)[metric])
                out[r["id"]][k] = v
        return out
    for metric in ("correct_oracle", "all_criteria", "auto_errors"):
        base = per_sr("R-FULL", metric)
        for arm in ARMS[1:]:
            oth = per_sr(arm, metric)
            pairs = {s: [(base[s][k], oth[s][k]) for k in base[s] if k in oth.get(s, {})] for s in base}
            pairs = {s: v for s, v in pairs.items() if v}
            if pairs: P2["comparisons"][f"R-FULL minus {arm} | {metric}"] = boot_diff(pairs)

    # deteksi fault terkonfirmasi (E1)
    if FR:
        conf = {it["itemId"]: vote([col(FR[c], it["itemId"], "caused_by_fault_yes_no_unsure") for c in FR]) for it in key["faultCandidates"]}
        per = collections.defaultdict(set)
        for it in key["faultCandidates"]:
            if conf[it["itemId"]] == "yes":
                for rp in it["reps"]: per[it["faultId"]].add(rp["rep"])
        run_faults = sorted({re.match(r"^revfault-(F\d{2})-", l).group(1) for l in fault_labels})
        prim = sorted(f for f in run_faults if len(per[f]) >= 2); sec = sorted(f for f in run_faults if len(per[f]) >= 1)
        from statsmodels.stats.proportion import proportion_confint as pc
        ci = lambda x, n: [round(100 * v, 1) for v in pc(x, n, method="beta")] if n else None
        insc = [f for f in IN_SCOPE if f in run_faults]
        P2["faults"] = dict(faults_run=len(run_faults), detected_ge2_reps=prim, detected_ge1_rep=sec,
            rate_all=f"{len(prim)}/{len(run_faults)}", ci_all_pct=ci(len(prim), len(run_faults)),
            rate_in_scope=f"{len([f for f in prim if f in insc])}/{len(insc)}", ci_in_scope_pct=ci(len([f for f in prim if f in insc]), len(insc)),
            candidate_majority=collections.Counter(str(v) for v in conf.values()))

    # reliabilitas penilai baru (G.5)
    try:
        import krippendorff
        items = [it["itemId"] for it in key["steps"]]
        enc = {"R1_relevance_0_1_2": ({"0": 0, "1": 1, "2": 2}, "ordinal"), "R2_correct_yes_no_unsure": ({"yes": 1, "no": 0}, "nominal"),
               "R3_decision_accept_edit_reject": ({"accept": 0, "edit": 1, "reject": 2}, "nominal")}
        P2["irr_alpha"] = {}
        for c_, (m, lvl) in enc.items():
            data = np.array([[m.get(col(ST[c], i, c_), np.nan) for i in items] for c in codes], float)
            P2["irr_alpha"][c_] = round(float(krippendorff.alpha(reliability_data=data, level_of_measurement=lvl)), 3)
    except ImportError:
        P2["irr_alpha"] = "krippendorff tidak terpasang"

    # kesesuaian mayoritas baru vs mayoritas asli pada item yang dinilai ulang (G.5)
    okey = json.load(open(os.path.join(ROOT, "raqa", "review", "KEY-jangan-dibagikan.json")))
    OST = {k: read(os.path.join(ROOT, "raqa", "review", f"step-ratings-{k}.csv")) for k in ("R1", "R2", "R3")}
    old_item = {(o["label"], it["scenarioId"], o["stepIndex"]): it["itemId"] for it in okey["steps"] for o in it["occurrences"]}
    pairs = {}
    for (lab, sid, idx), oid in old_item.items():
        nid = occ.get((lab, sid, idx))
        if nid: pairs[oid] = nid
    old_dec = {oid: maj([(OST[k][oid]["R3_decision_accept_edit_reject"] or "").strip().lower() for k in OST]) for oid in pairs}
    both = [(old_dec[o], sdec[n]) for o, n in pairs.items() if old_dec[o] and sdec.get(n)]
    P2["old_vs_new_decision_majority"] = dict(items_rerated=len(pairs), both_majority=len(both), agree=sum(a == b for a, b in both),
                                              crosstab={f"{a}->{b}": v for (a, b), v in sorted(collections.Counter(both).items())})

    # 8B (G.6): unit langkah unik dari run abl8b-*
    s8 = [it for it in key["steps"] if any(o["prefix"].startswith("abl8b") for o in it["occurrences"])]
    j8 = [it for it in s8 if sdec[it["itemId"]]]
    auto8 = [it for it in j8 if any(o["prefix"].startswith("abl8b") and o["gate"] == "auto" for o in it["occurrences"])]
    P2["8B"] = dict(unique_steps=len(s8), judged=len(j8), accept=f"{sum(sdec[i['itemId']] == 'accept' for i in j8)}/{len(j8)}",
                    auto_accepted_not_accept=f"{sum(sdec[i['itemId']] != 'accept' for i in auto8)}/{len(auto8)}")
    rev_labels = sorted({l for arm in ARMS for k in reps for l in (f"rev-r{k}-{arm}", f"revb-r{k}-{arm}") if exists(l)})
    n_sc, n_st = disputed_sets(key["steps"], key["scenarios"], ST, SR, codes, rev_labels, load, occ)
    sheet = lambda n: {**read(os.path.join(REV1, "paket", n)), **read(os.path.join(REV, "paket", n))}
    nsheet_sc = sheet("scenario-sheet.csv"); nsheet_st = sheet("step-sheet.csv")
    rows = [[i, "scenario", nsheet_sc[i]["goal"], nsheet_sc[i]["acceptance_criteria"], nsheet_sc[i]["asserted_steps"],
             anon([SR[c][i]["covered_criteria_numbers"] for c in codes], i), "", "", "", ""] for i in n_sc]
    rows += [[i, "step", nsheet_st[i]["goal"], nsheet_st[i]["acceptance_criteria"], nsheet_st[i]["proposed_step"],
              anon([f"relevance {ST[c][i]['R1_relevance_0_1_2']}, correct {ST[c][i]['R2_correct_yes_no_unsure']}" for c in codes], i), "", "", "", ""] for i in n_st]
    if not SUFFIX: write_csv_once(os.path.join(REV, "adjudication-sheet-new.csv"), ADJ_HEADER, rows)
    P2["adjudication_new_set"] = {"scenario_items": n_sc, "step_items": n_st}
    OUT["part2_ratings"] = P2
else:
    OUT["part2_ratings"] = f"belum lengkap: butuh KEY batch 2 dan >= 2 penilai yang menilai semua item (penilai: {codes}; item belum dinilai: {missing or 'semua batch 2'})"

json.dump(OUT, open(OUTF, "w"), indent=1, ensure_ascii=False, default=lambda o: dict(o) if isinstance(o, collections.Counter) else str(o))
print(json.dumps(OUT, indent=1, ensure_ascii=False, default=str)[:6000])
