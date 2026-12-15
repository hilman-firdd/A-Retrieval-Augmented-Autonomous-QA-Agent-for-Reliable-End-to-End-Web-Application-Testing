"""Tables S7-S11 of appendix/supplementary.md (revision of December 2026), generated from the analysis outputs.

Run from the repository root:  python3 -I reanalysis/make_supplementary_tables.py
Reads scenario_selection.csv, revision_dec2026.json, reanalysis.json, revision_runs_analysis.json and
revision_runs_analysis_revb.json, and replaces everything after the marker line in appendix/supplementary.md."""
import csv, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
J = lambda f: json.load(open(P("reanalysis", f), encoding="utf-8"))
MARK = "<!-- generated: reanalysis/make_supplementary_tables.py -->"
dec, irr = J("revision_dec2026.json"), J("reanalysis.json")["irr"]
rev, revb = J("revision_runs_analysis.json"), J("revision_runs_analysis_revb.json")
out = [MARK, ""]
w = out.append


def table(head, rows):
    w("| " + " | ".join(head) + " |"); w("|" + "---|" * len(head))
    for r in rows: w("| " + " | ".join(str(x) for x in r) + " |")
    w("")


# ---------------------------------------------------------------- S7
S = list(csv.DictReader(open(P("appendix", "scenario_selection.csv"), encoding="utf-8")))
inc = [r for r in S if r["included"] == "yes"]
part = [r for r in inc if "partial" in r["reason_en"]]
w("## S12. Selection of the scenarios\n")
w(f"**Table S7. The {len(S)} catalogue scenarios: {len(inc)} included ({len(part)} of them only partly expressible) and "
  f"{len(S) - len(inc)} excluded**\n")
table(["Scenario", "Correct verdict", "Included", "What the agent can check, or reason for exclusion"],
      [(r["scenario_id"], r["ground_truth"], r["included"], r["reason_en"].replace("|", "/").replace("<", "&lt;")) for r in S])
w("The reasons were recorded in `scenarios/prereg-ablation.json` before the first agent run. Source: `appendix/scenario_selection.csv`.\n")

# ---------------------------------------------------------------- S8
w("## S13. Variation between runs\n")
w("**Table S8. Automatic completions in three runs per configuration (n completed / n assessable)**\n")
rows = []
for model, cfgs in dec["R4_run_to_run"].items():
    for c, v in cfgs.items():
        rows.append((model, c, *v["per_run"], f'{v["range_pp"]:.1f}',
                     f'{v["same_outcome_all_runs"]}/{v["scenarios_assessable_in_all_runs"]}'))
table(["Model", "Configuration", "Run 1", "Run 2", "Run 3", "Range (pp)", "Same outcome in all runs"], rows)
w("With Qwen3 4B, run 1 is the main analysis and runs 2 and 3 are robustness runs; with Qwen3 8B all three are robustness runs. "
  "The robustness runs were not pre-registered. Source: `revision_dec2026.json`.\n")

# ---------------------------------------------------------------- S9
w("## S14. Examples of gate decisions\n")
w("**Table S9. Steps of the 57 unique steps by gate decision and majority reference**\n")
rows = []
for g, items in dec["R16_examples"].items():
    for x in items[:4]:
        rows.append((g, x["config"], x["scenario"], "`" + x["step"].replace("|", "/") + "`", x["c_loc"], x["c_t"], x["raters_majority"]))
table(["Group", "Configuration", "Scenario", "Step", "c^loc", "c_t", "Majority"], rows)
w("Group sizes: " + "; ".join(f"{k}: {v}" for k, v in dec["R16_group_sizes"].items()) + ". At most four examples per group are shown.\n")

# ---------------------------------------------------------------- S10
w("## S15. Agreement among the original raters\n")
w("**Table S10. Reliability of the human labels (three raters, 70 steps, 22 scripts)**\n")
f = lambda d, k: f'{d[k]:.3f} [{d[k + "_ci"][0]:.3f}, {d[k + "_ci"][1]:.3f}]' if d.get(k + "_ci") else "–"
table(["Judgement", "Krippendorff's α [95% CI]", "Gwet's AC1 [95% CI]"],
      [(n, f(irr[k], "alpha"), f(irr[k], "ac1")) for n, k in (
          ("Step relevance (ordinal)", "relevance"), ("Step decision (accept, edit, reject)", "decision3"),
          ("Step accepted vs not accepted", "accept_binary"), ("Expected value correct", "correct"),
          ("Criteria covered by a script", "criterion_coverage"))])
w("This was Table III of the first submitted version. Gwet's AC1 (K. L. Gwet, Br. J. Math. Stat. Psychol., vol. 61, no. 1, pp. 29–48, "
  "2008) is less affected by skewed categories than κ. Source: `reanalysis.json`.\n")

# ---------------------------------------------------------------- S11
ARMS = ["R-FULL", "R-RULE", "R-RAND", "R-NONE", "R-PLANNER", "R-CHECK", "R-A1N"]
w("## S16. Revision experiment (December 2026)\n")
w("**Table S11. Variants run in the loop: pre-registered runs, and the same runs with the affected ones replaced by a rerun**\n")
rows = []
for a in ARMS:
    for lab, d in (("pre-registered", rev), ("with rerun", revb)):
        p = d["part1_runs"][a]["pooled"]; v = d["part1_runs"][a]["variability"]["automatic_pass_per_rep"]
        rows.append((a, lab, f'{p["automatic_pass"]}/{p["assessable"]}', ", ".join(map(str, v)), p["infra_errors"],
                     f'{p["self_ref_auto_accepted"]}/{p["self_ref_proposed"]}', p["false_fail_must_pass"], p["s_auth_03_fail"]))
table(["Variant", "Runs", "Completed (n/N)", "Completed per run", "Infrastructure errors", "Self-referential checks auto-accepted",
       "False FAIL, must-pass", "S-AUTH-03 ended FAIL"], rows)
tot = sum(rev["part1_runs"][a]["pooled"]["infra_errors"] for a in ARMS)
ckr, ckb = (d["part1_runs"]["R-CHECK"]["pooled"] for d in (rev, revb))
w(f"N excludes infrastructure errors ({tot} of 357 scenario runs in the pre-registered runs). In the rerun, which was planned after the "
  "pre-registered runs and is therefore not pre-registered, only the ten affected variant and repetition pairs were run again, with "
  "requests to the external image host blocked. The completion check of R-CHECK was called "
  f'{ckr["completion_checks"]} times in the pre-registered runs and {ckb["completion_checks"]} times with the rerun; it judged the criteria '
  f'covered {ckr["completion_checks_covered"]} and {ckb["completion_checks_covered"]} times.\n')
r2 = rev["part2_ratings"]; al, fa = r2["irr_alpha"], r2["faults"]
w(f'**Seeded faults.** R-FULL ran three times on each of {fa["faults_run"]} faults. Detected: {fa["rate_all"]} (Clopper–Pearson 95% interval '
  f'{fa["ci_all_pct"][0]}% to {fa["ci_all_pct"][1]}%); among the three faults within reach of the scenarios (F01, F07, F14): '
  f'{fa["rate_in_scope"]} ({fa["ci_in_scope_pct"][0]}% to {fa["ci_in_scope_pct"][1]}%). Two candidates occurred, F09 and F13, each in one run and '
  "both on S-HOME-04; no candidate recurred in a second run, so the result does not depend on the ratings. The fault runs used the "
  "image-host block of the rerun.\n")
w("**New rating round, not used as a reference.** The plan asked for three new raters with at least one year of testing experience and an "
  "independent adjudicator. Before the runs it was reduced to two raters and an adjudicator, and the steps of the 4B and 8B robustness runs were dropped. "
  "Files arrived under three codes, but N1 and N3 were completed by the same person, so N3 was not used. N1 and N2 both reported less than "
  "one year of testing experience, and their script sheets of the first batch were identical. Agreement between N1 and N2 (Krippendorff's α): "
  f'decision {al["R3_decision_accept_edit_reject"]:.3f}, relevance {al["R1_relevance_0_1_2"]:.3f}, expected value {al["R2_correct_yes_no_unsure"]:.3f}. '
  "Values below zero mean less agreement than expected by chance. The ratings are released in `raqa/review-rev/`; all deviations are listed in "
  "`raqa/HASIL-HITL-ABLASI.md`, section 5.\n")
ao = rev["adjudication_original"]["table_iii_majority_plus_adjudication"]
w("**Adjudication by the first author, not independent.** The first author adjudicated the disputed items of the original ratings (six scripts and step "
  "L036). With these decisions the correct-oracle endpoint would be " + ", ".join(f'{c} {v["correct_oracle"]}' for c, v in ao.items()) +
  ", and every criterion would be covered in " + ", ".join(f'{c} {v["all_criteria"]}' for c, v in ao.items()) +
  ". These values are given for transparency only and are not used in the article.\n")

path = P("appendix", "supplementary.md")
txt = open(path, encoding="utf-8").read().split(MARK)[0].rstrip() + "\n\n"
open(path, "w", encoding="utf-8").write(txt + "\n".join(out).rstrip() + "\n")
print("appendix/supplementary.md: Tables S7-S11 written")
