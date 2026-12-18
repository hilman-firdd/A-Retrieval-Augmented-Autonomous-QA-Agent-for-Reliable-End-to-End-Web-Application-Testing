# Replication package

This package supports the manuscript "Offline Human Review Reveals Overstated Success and Confidence Signals in an
LLM Web Testing Agent". It allows two different things, which should not be confused:

1. **Recomputing every reported number from the released logs and ratings.** This needs only Node.js (no extra
   packages) and Python 3 with numpy, scipy, statsmodels, krippendorff, and matplotlib. No access to the tested
   application is needed.
2. **Re-running the agent or the baseline suite.** This needs the tested application and its database, which are
   not public. The agent code, prompt, configuration, and dependency locks are included so the procedure can be
   inspected and applied to another application, but the original runs cannot be repeated by outside readers.

## Contents

| Path | What it is |
|---|---|
| `raqa/src/` | Agent source. `agent.js` holds the system prompt, the gate (`score()`, `gate()`), and the stopping rules in `runScenario()` (planner done flag, repeated accepted step, step budget); `locatorScore.js`, `oracle.js`, `stubReviewer.js`, `retrieval.js`, `config.js` hold the formulas, stub rule, and parameters (τ = 0.8, audit 5 %, seed 1; RRF κ = 60; top-5). |
| `raqa/scripts/ablation-configs.js` | The six configurations (A0, A1, A2, A3, A6, A7). |
| `package-lock.json`, `raqa/package-lock.json` | Dependency locks. Models: Qwen3 4B (`qwen3:4b`, Ollama ID 359d7dd4bcda, Q4_K_M) and nomic-embed-text (ID 0a109f422b47) via Ollama 0.33.3. |
| `scenarios/catalog.json`, `scenarios/prereg-ablation.json`, `scenarios/ground-truth.json` | Scenario catalogue (a retrieval source), pre-registered scenario set, and correct verdicts. |
| `results/runs/baseline/`, `README.md` (section "Temuan awal") | The other two retrieval sources: baseline execution traces and defect notes. |
| `raqa/runs/abl-*/results.json` | Per-step logs: proposed step, cited units, c_act, c_loc, c_orc, c_t, gate decision, stub answer, execution result. |
| `raqa/review/` | Anonymised ratings (R1–R3), rating sheets, hidden key that maps items to configurations, rater guide. |
| `results/metrics/` | Baseline flakiness and fault-detection summaries. `faults/faults.csv` describes each seeded fault (category, location, change). The patch files are not public because they contain source code of the closed application (see the note at the end). |
| `raqa/scripts/compare_runs.py` | Compares later runs (larger model, repeated runs) with the original ablation; needs no human labels. Not used for any number in the manuscript. |
| `reanalysis/` | Scripts added for the revised manuscript (gate signals, agreement, endpoints, figures, traces). |
| `appendix/` | `verified_success_trace.csv` (success-tracing table) and `example_traces.md` (one successful and one failed trace). |

## From scripts to tables and figures

Run all commands from the package root unless stated otherwise.

Note on the version submitted in November 2026. The manuscript is now titled "When Completion Is Not Test Adequacy:
An LLM Web Testing Agent and Its Escalation Gate" and was shortened to the journal's page limit. Table numbers in the
"Manuscript item" column below follow the earlier version. In the submitted version the article keeps three tables
(Table I: automatic and reviewer-supported task success; Table II: gate variants on the 57 unique steps; Table III:
reliability of the human labels), and the other tables are in `appendix/supplementary.md` (Table S1: levels of
evidence; S2: units of analysis; S3: baseline suite; S4: causes of the 19 failures; S5: rating-aggregation
sensitivity; S6: closest work). The commands and the numbers they produce are unchanged. The audit trail of the
rating files is in `raqa/review/rater-ledger.csv` and `raqa/review/rater-independence-audit.csv`.

Note on the revised version (December 2026, tag `juita-revision-1`). The article now has Table I (automatic and
reviewer-supported task success), Table II (agent variants run in the loop, revision experiment) and Table III (gate
variants on the 57 unique steps). The reliability of the human labels moved to supplementary Table S10. Tables S7 to
S11 are new: scenario selection, run-to-run variation, example steps, rater agreement, and the revision reruns. All
commands below were re-run on 15 December 2026 and every number was unchanged.

Correction of 15 December 2026 (tag `juita-revision-3`). The self-referential rule is now identified from the content of
each logged step (an attribute check whose expected value is the attribute name), as in `raqa/src/agent.js`, in
`gate_irr_reanalysis.py`, `audit_nov2026.py`, `repeats_unique.py`, `analyze-hitl.js`, and `analyze-repeats.js`. Earlier
versions inferred it from the logged scores and missed one A2 step (L067). Rule-only on the 57 unique steps is now
kappa 0.858 (30/34; 4/27), and 4B has 136 of 340 self-referential steps. All other numbers are unchanged; the list is in
`manuscript-claims-verification.md` and `raqa/HASIL-HITL-ABLASI.md` section 5.

Correction of 19 December 2026 (tag `juita-revision-4`). Supplementary Table S6 now states that escalated steps went to
a stub during live runs; human raters assessed the recorded steps offline. No code, analysis, log, rating, or number
changed.

| Manuscript item | Command | Output to compare |
|---|---|---|
| Table I | `results/metrics/baseline/summary.json`, `results/metrics/baseline-local/summary.json` (produced by `scripts/compute-metrics.js` from the run reports) | 12 and 1 flaky tests |
| RQ1 McNemar test | `python3 -I reanalysis/baseline_mcnemar.py` | 12 vs 1 discordant tests, p = 0.0034 |
| Table II, κ = 0.648 | `node raqa/scripts/h0-failure-classification.js analyze raqa/review/h0-sheet-R2.csv` | κ = 0.648, 16/19 |
| Fault detection (8/25) | `results/metrics/fault-detection/summary.json` | 8 of 25 |
| Table III (pre-registered endpoint, Δ, Holm p, steps accepted) | `node raqa/scripts/analyze-hitl.js --baseline A0` | `raqa/review/analysis.md`, tables H2 and A1 |
| Table III (correct-oracle and all-criteria columns, n/N); source of every completion (RQ2) | `python3 -I reanalysis/endpoints_and_trace.py .` | printed counts (26 completions, all from the repeated-step rule; planner done flag on 0 of 133 steps); `appendix/verified_success_trace.csv` |
| Tables IV and V, Fig. 2, κ values in RQ3 | `cd reanalysis && python3 -I gate_irr_reanalysis.py .. reanalysis.json && python3 -I make_fig2.py` | `reanalysis.json` (A0, Table V, τ sweep, random baseline for A0), `table_iv_unique.json` (every Table IV row and the random baseline for the 57 unique steps), `fig2_gate.png` |
| Robustness runs (three 4B repetitions, three 8B repetitions; not pre-registered) | `cd raqa && node scripts/analyze-repeats.js --group 4b=abl,abl4b-r2,abl4b-r3 --group 8b=abl8b-r1,abl8b-r2,abl8b-r3 && cd ..` and `python3 -I reanalysis/repeats_unique.py . reanalysis/repeats_unique.json` | `raqa/review/analysis-repeats.md` (occurrence-based); `reanalysis/repeats_unique.json` (unique labelled steps for 4B, objective measures for both models) |
| Example traces | `cd reanalysis && python3 -I example_traces.py` | `appendix/example_traces.md` |
| Revision of November 2026: Table III counts and Wilson intervals, Table VI (rating-aggregation sensitivity), scenario-cluster bootstrap for step proportions, signal AUROC and distributions, S-AUTH-03 trace citations | `python3 reanalysis/audit_nov2026.py . reanalysis/audit_nov2026.json` | `reanalysis/audit_nov2026.json` (e.g. full gate κ 0.431–0.758 across rules; three signals −0.178 to 0.035; auto-acceptance error 4/24, cluster 95% [0.0, 40.0]) |
| Revision of December 2026 (post hoc on existing logs): τ sweep (coverage, escalation recall, auto-acceptance error), scenario-aware random gate, paired Newcombe intervals vs A0, run-to-run variability, example step groups, revised Fig. 2 | `python3 -I reanalysis/revision_dec2026.py` | `reanalysis/revision_dec2026.json`, `reanalysis/fig_tau_sweep.png`, `reanalysis/fig2_gate_v2.png` |
| Revision of December 2026: included and excluded scenarios with reasons (reviewer #3) | `python3 -I reanalysis/scenario_selection.py` | `appendix/scenario_selection.csv` (17 included, 14 excluded) |
| Revision of December 2026 (pre-registered in `raqa/PRAREG-REVISI-DES2026.md`): live gate arms, stop rules, A1′, agent on seeded faults, new independent ratings and adjudication | `node raqa/scripts/verify-revision-wiring.js`, then the commands in `raqa/RUNBOOK-REVISI-DES2026.md`, then `python3 -I reanalysis/revision_runs_analysis.py` | `reanalysis/revision_runs_analysis.json`; with `--substitute revb` (supplementary reruns, not pre-registered) `revision_runs_analysis_revb.json`. Two raters only, see `raqa/HASIL-HITL-ABLASI.md` section 5 |
| Revised manuscript (December 2026): Fig. 1 and Fig. 2 | `python3 reanalysis/make_fig_revision.py` (needs matplotlib) | `reanalysis/fig1_steps_v2.png`, `reanalysis/fig2_gate_v3.png` |
| Submitted manuscript, Fig. 2 (three gate variants and threshold sweep) | `python3 reanalysis/make_fig2_manuscript.py` (needs matplotlib) | `reanalysis/fig2_manuscript.png` |
| Revised manuscript (December 2026): supplementary Tables S7 to S11 | `python3 -I reanalysis/make_supplementary_tables.py` | sections S12 to S16 of `appendix/supplementary.md` |

The original analysis script (`raqa/scripts/analyze-hitl.js`) was re-run on 26 October 2026. All numbers in
`raqa/review/analysis.md` were unchanged; only table labels were updated to the manuscript's terms (pre-registered and
correct-oracle endpoints) and the ground-truth path is now stored relative to the repository root.

`raqa/review/analysis.md` also has Table H3-K, which pools step **occurrences** over the five retrieval
configurations (n = 112; κ = 0.785; 6 of 59 auto-accepted not accepted). The manuscript reports the same analysis on
**unique steps** (Table IV; n = 57; κ = 0.747; 4 of 24), because one step can occur in several configurations and
occurrences are not independent observations. Both come from the same logs and ratings.

## Pre-registration and deviations

- Application version frozen at commit 91db4a96; scenario set and ground truth pre-registered in commit 9a71508
  (23 September 2026, 21:45 WIB), before the first agent run.
- Post hoc additions, all labelled as such in the manuscript: the correct-oracle rule; the signal-level gate
  analysis; the all-criteria column; the unique-step analysis.
- The self-referential rule in the gate (`raqa/src/agent.js`, `score()`) is present from the first commit of this
  repository (939fb70, 22 September 2026) and was active in the pilot run `raqa/runs/raqa-v3`, so it was in place
  before the pre-registration and before every ablation run. It was not described in the earlier manuscript version
  and is now Eq. (5).
- Not run although planned: configuration A4 (no defect notes) and the interactive review sessions (H2).
- The robustness runs (`abl4b-r2/r3-*`, `abl8b-r1/r2/r3-*`, 26–27 October 2026) were not pre-registered. They used
  the agent code of commit f7c08a0, which adds a 5-minute limit per model call and marks scenarios whose start page
  did not load as infrastructure errors; see `raqa/runs/repeats-manifest.json`.
- Rating files set aside before analysis: see the manuscript (Method, Ablation and Human Verification). These
  decisions were made when the files arrived and were not pre-registered.
- The manual timing pilot in `raqa/review/manual-timing.csv` is not reported in the manuscript (one tester, different
  device and deployment, tester had seen the agent's output).

## Note on the seeded-fault patches and the repository history

The manuscript states that the SIMASIS code and database are not public. The patch files of the 25 seeded faults
contained diff excerpts of SIMASIS source code, so on 27 October 2026 they were removed from the repository and from
its whole git history. `faults/faults.csv` remains as the public description of each fault, and the fault-detection
results in `results/` are unchanged.

Removing the files rewrote the history, so every commit hash changed. File contents, author dates, and commit dates
were kept; only the patch files are missing. Hashes written into run logs before the rewrite refer to the old
history. In particular, `raqa/runs/abl-manifest.json` records the pre-registration commit as `7b08f799…`; this is
commit `9a71508` in the current history, and `scenarios/prereg-ablation.json`, `scenarios/ground-truth.json`, and
`raqa/src/agent.js` are byte-identical in both.

| Commit | Old hash | Current hash |
|---|---|---|
| First commit (self-referential rule already in `raqa/src/agent.js`) | 0eda785 | 939fb70 |
| Experiment plan (`raqa/EKSPERIMEN-HITL-ABLASI.md`) | 59fd9b2 | 8048b13 |
| Pre-registration (23 Sep 2026, 21:45 WIB) | 7b08f79 | 9a71508 |
| HITL and ablation results | 36cdc96 | b03372d |
| Gate component analysis (H3-K) | 45b4221 | 4400117 |
| Robustness runs (4B and 8B) | 92ede45 | f7c08a0 |
| Alignment with the JUITA manuscript | b062e35 | eecfe34 |
