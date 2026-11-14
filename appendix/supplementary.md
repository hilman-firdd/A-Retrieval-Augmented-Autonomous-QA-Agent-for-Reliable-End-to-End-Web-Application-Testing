# Supplementary material

**When Completion Is Not Test Adequacy: An LLM Web Testing Agent and Its Escalation Gate**

This file holds the tables and details that were moved out of the article to meet the journal's page limit. Section, table, and reference numbers in square brackets refer to the article. All numbers come from the released logs and ratings and can be recomputed with the commands in `REPLICATION.md` (the analyses added in revision are in `reanalysis/audit_nov2026.py`).

## S1. Three levels of evidence

**Table S1. Three levels of evidence and what measures them in this study**

| Level | Question | Evidence used in this study | Gate component |
|---|---|---|---|
| Execution reliability | Do the step's action and check run without error? | Execution result; implicit oracle (page errors, HTTP 5xx, failed requests) | c^loc (locator ambiguity and stability); c^orc (page errors) |
| Retrieval grounding (not a level) | Does the step cite units that were retrieved for it? | Cited and retrieved units in the log | c^act |
| Assertion validity | Does the check test a relevant condition with a correct expected value? | Raters' relevance and expected-value judgements | Self-referential rule (one kind of tautology only) |
| Requirement-level adequacy | Do the checks of a scenario cover all its acceptance criteria? | Raters' judgement of the criteria each script covers | None |

The gate components are defined in Section II.B of the article. No component measures requirement-level adequacy.

## S2. Units of analysis

**Table S2. Units of analysis and how the counts relate**

| Unit | n | Derivation and use |
|---|---|---|
| Pre-registered scenarios | 17 | Of 31 catalogue scenarios; unit of task success (RQ2) |
| Configurations (main runs) | 6 | A0, A1 (policy ablation), A2, A3, A6, A7; one run each |
| Episodes | 102 | 17 scenarios × 6 configurations |
| Step occurrences | 133 | All steps in the 102 episodes; describe the logs, not independent |
| Unique steps rated | 70 | Identical steps merged within a scenario; rated by three raters |
| Unique steps of the five retrieval configurations | 61 | 70 steps without those that occur only in A1 |
| … with a majority decision | 57 | Unit of gate agreement (RQ3; Table II of the article and Table S5) |
| A0 steps with a majority decision | 21 | Of 22 A0 steps |
| Episodes with an accepted assertion | 30 | Their compiled scripts reduce to 22 unique scripts (criteria coverage) |
| Raters used | 3 | Four people returned six rating files (Section II.C) |
| Robustness episodes (not pre-registered) | 510 | 5 extra runs × 6 configurations × 17 scenarios; 16 excluded as infrastructure errors, leaving 494 assessable |

Seeded faults (25) and baseline tests (101) belong to RQ1 and are not used for the agent. Occurrence counts (133 step occurrences, 46 self-referential occurrences) describe the logs and are not independent observations.

## S3. Baseline suite (RQ1)

**Execution environment.** The suite and the agent ran on macOS (Darwin 25.6.0) on an Apple M3 Pro with 18 GB of memory, with Node.js 20.19.0 and Playwright 1.56.1 and its bundled Chromium. The suite uses role- and label-based locators and web-first assertions. Retries were disabled.

**Flakiness rate.** If test g passes in p(g) of k runs, the flakiness rate over the set of tests G is the number of tests with 0 < p(g) < k divided by the number of tests in G. The 101 tests are the desktop and mobile tests together. Tests in the same scenario and tests that depend on the same image host are not independent, so scenario-level figures are descriptive only.

**Table S3. Baseline suite over ten runs on each deployment**

| Measure | Staging | Local |
|---|---|---|
| Stable-pass tests | 50 | 82 |
| Stable-fail tests | 39 | 18 |
| Flaky tests | 12 | 1 |
| Flakiness rate, tests (%) | 11.88 | 0.99 |
| Flakiness rate, scenarios (%) | 20.00 | 3.33 |

**Table S4. Causes of the 19 tests that failed on the unseeded local instance**

| Cause | Class | Tests |
|---|---|---|
| No error message after e-mail login with wrong password | Product defect | 1 |
| Search button without an accessible name | Product defect | 2 |
| HTTP instead of HTTPS link to the admission site | Product defect | 1 |
| Login-page canonical URL points to the home page | Product defect | 1 |
| Icon characters inside accessible names | Test defect | 10 |
| Date read from article text | Test defect | 2 |
| News link check on the mobile layout | Test defect | 1 |
| Modal closes too slowly | Timing | 1 |

The login defect arises because the controller renames the validated field, so no error message appears after an e-mail login with a wrong password.

**Seeded faults.** Twenty new faults fall into four behaviour categories (input validation, business logic, navigation and state, and error handling). Five are real historical defects brought back by reverting their fixes; this group is defined by origin, not by behaviour. The suite detected 8 of 25 faults: 1 of 3 input-validation faults, 4 of 7 business-logic faults, 2 of 5 navigation faults, none of 5 error-handling faults, and 1 of 5 historical defects. Most misses had a clear reason: no scenario visits an invalid URL, no test checks sort order, and presence-only assertions do not notice unrelated items added to a list. A test that fails in only one of the three runs with a fault does not count as a detection.

## S4. Agent settings and the locator score

The planner, Qwen3 4B, runs locally at temperature 0 with seed 42. Each scenario starts from a fixed page for its feature. Two knowledge sources, QA documents and stored reviewer verdicts, were enabled but empty, so reviewer memory had no effect in these runs. The six defect notes describe defects outside the 17 scenarios used for the agent. A seeded random draw sent 5% of steps to an audit in every run. Every gate decision can be recomputed from the scores logged for each step in the released run files.

**Locator score.** The score looks at page elements that match the proposed role and accessible name, either exactly or as a substring. Each candidate ℓ gets a score S(ℓ) = 0.5·φ_hist − 0.3·φ_str − 0.2·φ_vol, where φ_hist = 1 if the same locator already worked earlier in the run, φ_str = min(1, (m − 1)/4) penalises a locator that matches m > 1 elements, and φ_vol = 1 if the name contains text that changes often, such as a date or a view counter. The weights were fixed before the study. With ℓ1 and ℓ2 the two best candidates, the locator score is 0 when there is no candidate, clip(S(ℓ1) + 1) when there is one candidate, and clip(S(ℓ1) − S(ℓ2)) otherwise, where clip keeps the value between 0 and 1. Steps that do not use a locator get a locator score of 1.

## S5. Robustness runs and the trace check (RQ2)

The robustness runs (two more runs of every configuration with Qwen3 4B and three with Qwen3 8B) were not pre-registered. They used the same prompt, seed, threshold, and step budget as the main runs. The code differed only by a 5-minute limit per model call and by recording scenarios whose start page did not load as infrastructure errors, which were left out (16 of 510 episodes; 6 with 4B and 10 with 8B). From 27 October 2026 the local server ran with four PHP worker processes.

**Automatic completion in the three 4B runs.** A0 completed 5 of 17 scenarios and A7 6 of 17 every time, and A1 none; A2 completed 4 or 5 of 17, A3 between 5 of 17 and 6 of 15, and A6 between 4 of 16 and 5 of 14 (denominators exclude scenarios whose start page did not load). In each configuration, 12 to 17 assessable scenarios had the same outcome in all three runs, although the step sequences often differed. The intervals of all configurations overlap widely.

**Trace of the failing baseline check.** The baseline traces include the suite's failing check on S-AUTH-03. In the six main runs, no step on S-AUTH-03 cited that trace; it was cited once, by A2 on S-AUTH-02. A3, which has no traces, behaved exactly like A0 on S-AUTH-03: its only step was the same rejected check on the password field's placeholder. In the robustness runs, the trace was cited on S-AUTH-03 only by the 8B agent in A2, which then failed on an attribute check that does not concern the error message.

**Step quality.** Between 33.3% and 45.8% of steps were rated irrelevant or tautological, and A0 and A1 differed little in step quality (11 of 21 against 7 of 15 decided steps accepted). In A2, two of the five completed scripts tested none of the acceptance criteria. Under the correct-oracle rule, automatic and reviewer-supported success are equal in five of six configurations. No reviewer-supported must-pass script contains an assertion that the majority rated incorrect, and these assertions passed when executed.

## S6. Rating procedure and rating files

The raters received their files individually, were not paid, and had not seen the agent or its output before rating. Five of the 70 steps had no majority because the raters chose accept, edit, and reject. Because the rating sheets did not show the cited units, the ratings judge the steps themselves, not whether retrieval supported them. The audit trail of the rating files is in `raqa/review/rater-ledger.csv` and `raqa/review/rater-independence-audit.csv` (codes only). The criteria for setting files aside were identical answers throughout, or near-identity with another rater's file.

## S7. Additional gate results (RQ3)

- If the one audited step in A0 is counted as an escalation, κ is 0.811 instead of 0.905.
- If 11 of the 21 A0 steps were picked at random, the chance of catching all 10 rejected steps would be 3.1 × 10⁻⁵. This is a conditional calculation, not an experiment with a random gate in the loop.
- A bootstrap over scenarios gives a 95% interval of [0.474, 0.961] for the κ of the full gate and [−0.243, 0.047] for the three signals on the 57 unique steps.
- On the 57 unique steps, the locator score took four values. On the 28 steps that the self-referential rule did not catch, 23 of which the majority accepted, the AUROC was 0.304 for the locator score and 0.443 for the three signals combined.
- Threshold: on A0, every τ above 0.3 and up to 0.925 gives the same decisions as τ = 0.8, and κ stayed between 0.717 and 1.0 for all thresholds with zero auto-acceptance error. On the 57 unique steps, lowering τ to any value above 0 only auto-accepts more steps that the raters accepted.
- Of the four unique steps accepted by the gate but not by the raters, three correctly checked the admission link in a smoke scenario whose criteria are about the page title and heading, and one checked that the password field contains the word "clear" when the criterion says the field should be cleared.
- In the 8B runs, the gate accepted the steps that checked only the login heading on S-AUTH-03, and the repeated-step rule ended the scenario.

## S8. Sensitivity to the way the ratings are combined (RQ4)

**Table S5. Sensitivity of the gate results to the way the ratings are combined (unique steps)**

| Reference rule | Steps (n) | κ, full gate | Auto-acceptance error | κ, rule only | κ, three signals | Self-ref. steps accepted |
|---|---|---|---|---|---|---|
| Absolute majority (main) | 57 | 0.747 | 4/24 | 0.824 | −0.059 | 0/29 |
| Unanimous | 37 | 0.754 | 3/13 | 0.820 | −0.032 | 0/23 |
| Raters 1 and 2 agree | 54 | 0.733 | 4/23 | 0.815 | −0.062 | 0/27 |
| Rater 1 only | 61 | 0.600 | 4/24 | 0.804 | −0.178 | 1/29 |
| Rater 2 only | 61 | 0.689 | 5/24 | 0.644 | 0.022 | 1/29 |
| Rater 3 only | 61 | 0.473 | 13/24 | 0.363 | 0.035 | 0/29 |
| Majority of accept vs not | 61 | 0.758 | 4/24 | 0.708 | 0.022 | 0/29 |
| Unanimous accept | 61 | 0.431 | 14/24 | 0.332 | 0.028 | 0/29 |
| Any rater accepts | 61 | 0.569 | 4/24 | 0.771 | −0.172 | 2/29 |

The first six rules drop steps without a reference; the last three keep all 61 unique steps of the five retrieval configurations. Auto-acceptance error: steps accepted by the gate but not by the reference. Self-ref.: self-referential steps accepted by the reference. Source: `reanalysis/audit_nov2026.py`.

The full gate's κ was lowest whenever the reference relied on rater 3, who accepted the fewest steps. Each rater accepted at most 1 of the 29 unique self-referential steps. The correct-oracle endpoint moved by at most two scenarios: A0, A3, and A6 had 4 or 5 reviewer-supported scenarios, A2 3 or 4, and A7 between 4 and 6. Computing reviewer-supported success from the criteria-coverage judgement alone did not change any configuration's result.

## S9. Closest related work

**Table S6. Comparison with the closest work**

| Study | Task | How outputs are checked | Abstention or escalation | Evaluation basis |
|---|---|---|---|---|
| AutoE2E [9] | Feature-driven E2E test generation | Score cut-off and LLM check on features | None described | Feature coverage on a benchmark |
| WebTestPilot [13] | NL requirements run as E2E tests | LLM pre- and postconditions; one retry | None described | Bug-injected apps; author-written ground truth |
| Salva and Taguelmimt [18] | LLM agents execute NL test cases | Readiness and observe guardrails | Inconclusive verdict; no person | Author-written outcomes, 20 runs |
| VALTEST [17] | Filter LLM-generated unit tests | Semantic entropy classifier | Threshold filter; no person | Execution on ground-truth code |
| Lim et al. [23] * | NL avionics procedures to a DSL | Deterministic tier plus LLM | Gate decides when to call the LLM | Exact match on industrial test split |
| This study | E2E testing of one web application | Implicit oracle and executed assertions | Gate escalates steps to a person | Offline review by three raters |

Based on the full texts of [9], [13], [18], and [17] (arXiv versions for the last three). \* Abstract only. "None described" means the paper does not describe it, not that it is absent. Work on unit-test generation that combines several quality dimensions [16] is not in the table.

## S10. Statistical notes

The bootstrap interval of a difference and the McNemar test answer different questions. The interval describes the size of the difference when scenarios are resampled, while McNemar uses only the scenarios on which the two configurations disagree. For A1 against A0 there are five such scenarios, all in one direction; with five discordant pairs the smallest possible two-sided exact p is 0.0625, which Holm's adjustment over five comparisons raises to 0.313. Bootstrap intervals describe uncertainty from the sample of scenarios and items; they do not estimate how much the agent varies from one run to the next. Clopper–Pearson intervals ignore that steps from the same scenario are related, which is why the main step-level proportions also carry a percentile bootstrap over scenarios (2,000 resamples); α uses a bootstrap over items. The eight alternative rating rules are each rater alone, unanimity, raters 1 and 2 only, and three binary rules that keep every item (majority of accept against not accept, unanimous accept, and any rater accepting).

## S11. Ethics, data handling, and declarations

**Ethics and data handling.** This study was not submitted to a research ethics committee, and no institutional determination on the need for review was sought. The authors judged that review was not required because the study involved no intervention on people and did not collect personal data. Human involvement was limited to the offline rating of agent outputs by QA practitioners, who gave consent to participate; the rated material contained no personal data, and the raters are identified only by codes. The local deployment used a copy of the SIMASIS production database. During the runs (September–October 2026) the copy still contained the original records; it was held only by the first author, who as the system's developer also has access to the production system. The tests and the agent visited only the public portal and the login page, never signed in with a user account, and the planner received only the accessibility snapshot of these pages and units from the scenario catalogue, baseline traces, and defect notes. The run logs store the proposed steps, cited units, scores, and the page URL and title, not page content. The first author checked all screenshots and logs for personal data before they were given to the raters and before release. On 14 November 2026, after all runs, the copy was anonymized: NIK/NIS numbers, addresses, and telephone numbers were replaced by salted hash values whose salt was discarded, names were replaced by anonymous labels, and no mapping to the original values was kept. Pesantren Persatuan Islam 27 Situaksan, Bandung, Indonesia, permitted the use of SIMASIS and of the database copy for testing and research; this permission was first given verbally by its leadership and was confirmed in letter No. 607/B.3-C.1/K.27/2026 of 14 November 2026.

**Author contributions.** Hilman Firdaus: conceptualization, methodology, software, investigation, data curation, formal analysis, writing (original draft). Wendy Sarasjati: supervision, writing (review and editing). Dhendra Marutho: supervision, writing (review and editing). Ahmad Ilham: supervision, writing (review and editing). All authors read and approved the final manuscript.

**Models and artefacts.** The models were run with Ollama 0.33.3: Qwen3 4B (ID 359d7dd4bcda, Q4_K_M), Qwen3 8B (ID 500a1f067a9f), and nomic-embed-text (ID 0a109f422b47). The package allows every reported number to be recomputed from the logs and ratings (recomputational reproducibility). It does not allow the experiment to be re-run (experimental reproducibility), because the following are not public: the SIMASIS source code and database, which belong to the pesantren; the seeded-fault patches, which contain that source code; and the rating files that were set aside, which were not kept. The pre-registration commit was made at 21:45 on 23 September 2026, before the first agent run. We used one browser engine.
