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
| … with a majority decision | 57 | Unit of gate agreement (RQ3; Table III of the article and Table S5) |
| A0 steps with a majority decision | 21 | Of 22 A0 steps |
| Episodes with an accepted assertion | 30 | Their compiled scripts reduce to 22 unique scripts (criteria coverage) |
| Raters used | 3 | Four people returned six rating files (Section II.C) |
| Robustness episodes (not pre-registered) | 510 | 5 extra runs × 6 configurations × 17 scenarios; 16 excluded as infrastructure errors, leaving 494 assessable |

The baseline tests (101) belong to RQ1 only; the 25 seeded faults were used for the baseline suite and, in the revision experiment, for the agent (Section S16). Occurrence counts (133 step occurrences, 46 self-referential occurrences) describe the logs and are not independent observations.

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
- If 11 of the 21 A0 steps were picked at random, the chance of catching all 10 rejected steps would be 3.1 × 10⁻⁵. This is a conditional calculation; a random gate was run in the loop in the revision experiment (Section S16).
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
| Salva and Taguelmimt [20] | LLM agents execute NL test cases | Readiness and observe guardrails | Inconclusive verdict; no person | Author-written outcomes, 20 runs |
| VALTEST [19] | Filter LLM-generated unit tests | Semantic entropy classifier | Threshold filter; no person | Execution on ground-truth code |
| Lim et al. [25] * | NL avionics procedures to a DSL | Deterministic tier plus LLM | Gate decides when to call the LLM | Exact match on industrial test split |
| This study | E2E testing of one web application | Implicit oracle and executed assertions | Gate escalates steps to a person | Offline review by three raters |

Based on the full texts of [9], [13], [20], and [19] (arXiv versions for the last three). \* Abstract only. "None described" means the paper does not describe it, not that it is absent. Work on unit-test generation that combines several quality dimensions [18] is not in the table.

## S10. Statistical notes

The bootstrap interval of a difference and the McNemar test answer different questions. The interval describes the size of the difference when scenarios are resampled, while McNemar uses only the scenarios on which the two configurations disagree. For A1 against A0 there are five such scenarios, all in one direction; with five discordant pairs the smallest possible two-sided exact p is 0.0625, which Holm's adjustment over five comparisons raises to 0.313. Bootstrap intervals describe uncertainty from the sample of scenarios and items; they do not estimate how much the agent varies from one run to the next. Clopper–Pearson intervals ignore that steps from the same scenario are related, which is why the main step-level proportions also carry a percentile bootstrap over scenarios (2,000 resamples); α uses a bootstrap over items. The eight alternative rating rules are each rater alone, unanimity, raters 1 and 2 only, and three binary rules that keep every item (majority of accept against not accept, unanimous accept, and any rater accepting).

## S11. Ethics, data handling, and declarations

**Ethics and data handling.** This study was not submitted to a research ethics committee, and no institutional determination on the need for review was sought. The study therefore cannot be said to meet institutional review requirements. It involved no intervention on people and did not set out to collect personal data. Human involvement was limited to the offline rating of agent outputs by QA practitioners, who gave consent to participate; the rated material contained no personal data, and the raters are identified only by codes. The local deployment used a copy of the SIMASIS production database. During the original and robustness runs (September–October 2026) the copy still contained the original records; it was held only by the first author, who as the system's developer also has access to the production system. The tests and the agent visited only the public portal and the login page, never signed in with a user account, and the planner received only the accessibility snapshot of these pages and units from the scenario catalogue, baseline traces, and defect notes. The run logs store the proposed steps, cited units, scores, and the page URL and title, not page content. The first author checked all screenshots and logs for personal data before they were given to the raters and before release. On 14 November 2026, after the original and robustness runs and before the revision runs of December 2026, the copy was anonymized: NIK/NIS numbers, addresses, and telephone numbers were replaced by salted hash values whose salt was discarded, names were replaced by anonymous labels, and no mapping to the original values was kept. Pesantren Persatuan Islam 27 Situaksan, Bandung, Indonesia, permitted the use of SIMASIS and of the database copy for testing and research; this permission was first given verbally by its leadership and was confirmed in letter No. 607/B.3-C.1/K.27/2026 of 14 November 2026.

**Author contributions.** Hilman Firdaus: conceptualization, methodology, software, investigation, data curation, formal analysis, writing (original draft). Wendy Sarasjati: supervision, writing (review and editing). Dhendra Marutho: supervision, writing (review and editing). Ahmad Ilham: supervision, writing (review and editing). All authors read and approved the final manuscript.

**Models and artefacts.** The models were run with Ollama 0.33.3: Qwen3 4B (ID 359d7dd4bcda, Q4_K_M), Qwen3 8B (ID 500a1f067a9f), and nomic-embed-text (ID 0a109f422b47). The package allows every reported number to be recomputed from the logs and ratings (recomputational reproducibility). It does not allow the experiment to be re-run (experimental reproducibility), because the following are not public: the SIMASIS source code and database, which belong to the pesantren; the seeded-fault patches, which contain that source code; and the rating files that were set aside, which were not kept. The pre-registration commit was made at 21:45 on 23 September 2026, before the first agent run. We used one browser engine.

<!-- generated: reanalysis/make_supplementary_tables.py -->

## S12. Selection of the scenarios

**Table S7. The 31 catalogue scenarios: 17 included (7 of them only partly expressible) and 14 excluded**

| Scenario | Correct verdict | Included | What the agent can check, or reason for exclusion |
|---|---|---|---|
| S-SMOKE-01 | PASS | yes | page title and main heading (HTTP status not reachable -> partial) |
| S-PAGE-01 | PASS | no | parameterised over 48 pages; requires iterating over many pages |
| S-NAV-01 | PASS | no | checks all menu items at once (many elements) |
| S-NAV-02 | PASS | yes | hover menu, click item, expectURL, destination heading |
| S-HOME-01 | PASS | yes | href attribute of the 'Daftar PSB' button |
| S-HOME-02 | PASS | yes | click 'Info Terbaru', expectURL, heading 'Berita Terbaru' |
| S-HOME-03 | PASS | yes | click statistic link, expectURL contains anchor (HTTP status of the alumni page not reachable -> partial) |
| S-HOME-04 | PASS | yes | click 'Selengkapnya', modal title visible (number of controls and modal closing not reachable -> partial) |
| S-HOME-05 | PASS | yes | click news card, article heading equals the card title read on the page |
| S-HOME-06 | PASS | yes | click FAQ question, answer visible |
| S-NEWS-01 | PASS | yes | page 1 shows cards (comparison of page 1 and page 2 not reachable -> partial) |
| S-NEWS-02 | PASS | no | requires counting/aggregation across pages |
| S-NEWS-03 | PASS | no | requires counting and comparing two URLs |
| S-NEWS-04 | PASS | no | checks the dates of all cards (many elements) |
| S-NEWS-05 | PASS | yes | click card, expectURL, heading equals card title (date comparison not reachable -> partial) |
| S-NEWS-06 | PASS | yes | breadcrumb visible, share-link href contains the article URL (starts at RAQA_ARTICLE_PATH) |
| S-NEWS-07 | PASS | yes | 'Artikel Terkait' list not empty (condition 'does not contain its own URL' not reachable -> partial; starts at RAQA_ARTICLE_PATH) |
| S-NEWS-08 | PASS | no | numeric comparison after reload |
| S-NEWS-09 | PASS | yes | click student article, heading equals card title |
| S-NEWS-10 | PASS | no | reads the clipboard |
| S-AUTH-01 | PASS | yes | username/password inputs visible, type=password (enabled button and CSRF not reachable -> partial) |
| S-AUTH-02 | PASS | yes | submit empty form, stays on /login, validation message |
| S-AUTH-03 | FAIL | yes | enter wrong credentials, stays on /login, error message (ground truth: FAIL, real defect) |
| S-AUTH-04 | PASS | no | requires a test account (also skipped by B1) |
| S-AUTH-05 | PASS | yes | click 'Kembali ke Landing Page', expectURL portal |
| S-LINK-01 | PASS | no | HTTP requests to all links |
| S-LINK-02 | FAIL | no | checks all links (ground truth FAIL, but outside the vocabulary) |
| S-LINK-03 | PASS | no | HTTP requests to all images |
| S-QUAL-01 | FAIL | no | axe-core scan (not a UI action) |
| S-QUAL-02 | FAIL | no | &lt;link rel=canonical> tag is not in the accessibility tree |
| S-QUAL-03 | PASS | no | mobile viewport measurement |

The reasons were recorded in `scenarios/prereg-ablation.json` before the first agent run. Source: `appendix/scenario_selection.csv`.

## S13. Variation between runs

**Table S8. Automatic completions in three runs per configuration (n completed / n assessable)**

| Model | Configuration | Run 1 | Run 2 | Run 3 | Range (pp) | Same outcome in all runs |
|---|---|---|---|---|---|---|
| Qwen3 4B | A0 | 5/17 | 5/17 | 5/17 | 0.0 | 17/17 |
| Qwen3 4B | A1 | 0/17 | 0/17 | 0/17 | 0.0 | 17/17 |
| Qwen3 4B | A2 | 5/17 | 4/17 | 5/17 | 5.9 | 15/17 |
| Qwen3 4B | A3 | 5/17 | 5/17 | 6/15 | 10.6 | 13/15 |
| Qwen3 4B | A6 | 5/17 | 5/14 | 4/16 | 10.7 | 12/13 |
| Qwen3 4B | A7 | 6/17 | 6/17 | 6/17 | 0.0 | 17/17 |
| Qwen3 8B | A0 | 13/17 | 12/15 | 13/17 | 3.5 | 15/15 |
| Qwen3 8B | A1 | 0/17 | 0/17 | 0/17 | 0.0 | 17/17 |
| Qwen3 8B | A2 | 11/17 | 11/16 | 12/17 | 5.9 | 15/16 |
| Qwen3 8B | A3 | 12/16 | 13/17 | 11/16 | 7.7 | 13/15 |
| Qwen3 8B | A6 | 10/17 | 9/16 | 10/15 | 10.4 | 13/14 |
| Qwen3 8B | A7 | 12/17 | 12/16 | 11/16 | 6.2 | 13/15 |

With Qwen3 4B, run 1 is the main analysis and runs 2 and 3 are robustness runs; with Qwen3 8B all three are robustness runs. The robustness runs were not pre-registered. Source: `revision_dec2026.json`.

## S14. Examples of gate decisions

**Table S9. Steps of the 57 unique steps by gate decision and majority reference**

| Group | Configuration | Scenario | Step | c^loc | c_t | Majority |
|---|---|---|---|---|---|---|
| auto-accepted, raters accepted | A2 | S-AUTH-05 | `expectAttribute link "Kembali ke Landing Page" href='http://127.0.0.1:8000'` | 1 | 1 | accept |
| auto-accepted, raters accepted | A3 | S-HOME-01 | `expectAttribute link "Daftar PSB " href='https://psb.pesantrenpersis27.com'` | 1 | 1 | accept |
| auto-accepted, raters accepted | A0 | S-HOME-01 | `expectAttribute link "Daftar PSB " href='https://psb.pesantrenpersis27.com'` | 1 | 1 | accept |
| auto-accepted, raters accepted | A7 | S-HOME-02 | `expectAttribute link "Info Terbaru" href='http://127.0.0.1:8000/portal/berita'` | 1 | 1 | accept |
| auto-accepted, raters did not accept (incorrect acceptance) | A6 | S-AUTH-03 | `expectAttribute textbox "Password" value='clear'` | 1 | 1 | edit |
| auto-accepted, raters did not accept (incorrect acceptance) | A6 | S-SMOKE-01 | `expectAttribute link "Daftar PSB " href='https://psb.pesantrenpersis27.com'` | 1 | 1 | reject |
| auto-accepted, raters did not accept (incorrect acceptance) | A6 | S-SMOKE-01 | `expectAttribute link "Daftar PSB" href='https://psb.pesantrenpersis27.com'` | 1 | 1 | reject |
| auto-accepted, raters did not accept (incorrect acceptance) | A2 | S-SMOKE-01 | `expectAttribute link "Daftar PSB" href='https://psb.pesantrenpersis27.com'` | 1 | 1 | reject |
| escalated by the self-referential rule, raters did not accept | A3 | S-AUTH-01 | `expectAttribute textbox "Email atau Username" placeholder='placeholder'` | 1 | 0 | edit |
| escalated by the self-referential rule, raters did not accept | A0 | S-AUTH-01 | `expectAttribute textbox "Email atau Username" placeholder='placeholder'` | 1 | 0 | edit |
| escalated by the self-referential rule, raters did not accept | A6 | S-AUTH-01 | `expectAttribute textbox "Email atau Username" placeholder='placeholder'` | 1 | 0 | edit |
| escalated by the self-referential rule, raters did not accept | A7 | S-AUTH-01 | `expectAttribute textbox "Email atau Username" placeholder='placeholder'` | 1 | 0 | edit |
| escalated by the locator score | A3 | S-HOME-04 | `click button "Selengkapnya" value='Selengkapnya'` | 0.7 | 0.7 | accept |
| escalated by the locator score | A2 | S-NEWS-01 | `click link "2" value='http://127.0.0.1:8000/portal/berita?page=2'` | 0.3 | 0.3 | accept |
| escalated by the locator score | A0 | S-NEWS-01 | `expectAttribute link "2" href='http://127.0.0.1:8000/portal/berita?page=2'` | 0.3 | 0.3 | accept |

Group sizes: auto-accepted, raters accepted: 20; auto-accepted, raters did not accept (incorrect acceptance): 4; escalated by the self-referential rule, raters did not accept: 29; escalated by the locator score: 3. At most four examples per group are shown.

## S15. Agreement among the original raters

**Table S10. Reliability of the human labels (three raters, 70 steps, 22 scripts)**

| Judgement | Krippendorff's α [95% CI] | Gwet's AC1 [95% CI] |
|---|---|---|
| Step relevance (ordinal) | 0.618 [0.470, 0.744] | – |
| Step decision (accept, edit, reject) | 0.481 [0.361, 0.595] | 0.560 [0.430, 0.688] |
| Step accepted vs not accepted | 0.495 [0.336, 0.642] | 0.584 [0.431, 0.732] |
| Expected value correct | 0.296 [0.144, 0.437] | 0.353 [0.174, 0.530] |
| Criteria covered by a script | 0.720 [0.550, 0.861] | – |

This was Table III of the first submitted version. Gwet's AC1 (K. L. Gwet, Br. J. Math. Stat. Psychol., vol. 61, no. 1, pp. 29–48, 2008) is less affected by skewed categories than κ. Source: `reanalysis.json`.

## S16. Revision experiment (December 2026)

**Table S11. Variants run in the loop: pre-registered runs, and the same runs with the affected ones replaced by a rerun**

| Variant | Runs | Completed (n/N) | Completed per run | Infrastructure errors | Self-referential checks auto-accepted | False FAIL, must-pass | S-AUTH-03 ended FAIL |
|---|---|---|---|---|---|---|---|
| R-FULL | pre-registered | 16/47 | 6, 5, 5 | 4 | 0/27 | 0 | 0 |
| R-FULL | with rerun | 18/51 | 6, 5, 7 | 0 | 0/29 | 0 | 0 |
| R-RULE | pre-registered | 18/45 | 7, 7, 4 | 6 | 0/27 | 0 | 0 |
| R-RULE | with rerun | 22/51 | 7, 7, 8 | 0 | 0/29 | 0 | 0 |
| R-RAND | pre-registered | 14/43 | 6, 6, 2 | 8 | 12/26 | 10 | 2 |
| R-RAND | with rerun | 19/51 | 6, 6, 7 | 0 | 13/29 | 12 | 1 |
| R-NONE | pre-registered | 13/42 | 6, 6, 1 | 9 | 25/27 | 22 | 3 |
| R-NONE | with rerun | 19/51 | 6, 6, 7 | 0 | 27/30 | 24 | 3 |
| R-PLANNER | pre-registered | 0/33 | 0, 0, 0 | 18 | 0/19 | 0 | 0 |
| R-PLANNER | with rerun | 0/51 | 0, 0, 0 | 0 | 0/28 | 0 | 0 |
| R-CHECK | pre-registered | 0/35 | 0, 0, 0 | 16 | 0/27 | 0 | 0 |
| R-CHECK | with rerun | 0/51 | 0, 0, 0 | 0 | 0/33 | 0 | 0 |
| R-A1N | pre-registered | 15/36 | 7, 5, 3 | 15 | 0/16 | 0 | 3 |
| R-A1N | with rerun | 21/51 | 7, 7, 7 | 0 | 0/24 | 0 | 3 |

N excludes infrastructure errors (76 of 357 scenario runs in the pre-registered runs). In the rerun, which was planned after the pre-registered runs and is therefore not pre-registered, only the ten affected variant and repetition pairs were run again, with requests to the external image host blocked. The completion check of R-CHECK was called 10 times in the pre-registered runs and 18 times with the rerun; it judged the criteria covered 0 and 0 times.

**Seeded faults.** R-FULL ran three times on each of 25 faults. Detected: 0/25 (Clopper–Pearson 95% interval 0.0% to 13.7%); among the three faults within reach of the scenarios (F01, F07, F14): 0/3 (0.0% to 70.8%). Two candidates occurred, F09 and F13, each in one run and both on S-HOME-04; no candidate recurred in a second run, so the result does not depend on the ratings. The fault runs used the image-host block of the rerun.

**New rating round, not used as a reference.** The plan asked for three new raters with at least one year of testing experience and an independent adjudicator. Before the runs it was reduced to two raters and an adjudicator, and the steps of the 4B and 8B robustness runs were dropped. Files arrived under three codes, but N1 and N3 were completed by the same person, so N3 was not used. N1 and N2 both reported less than one year of testing experience, and their script sheets of the first batch were identical. Agreement between N1 and N2 (Krippendorff's α): decision -0.277, relevance -0.212, expected value -0.267. Values below zero mean less agreement than expected by chance. The ratings are released in `raqa/review-rev/`; all deviations are listed in `raqa/HASIL-HITL-ABLASI.md`, section 5.

**Adjudication by the first author, not independent.** The first author adjudicated the disputed items of the original ratings (six scripts and step L036). With these decisions the correct-oracle endpoint would be A0 5/17, A1 0/17, A2 4/17, A3 5/17, A6 5/17, A7 6/17, and every criterion would be covered in A0 1/17, A1 0/17, A2 2/17, A3 1/17, A6 1/17, A7 2/17. These values are given for transparency only and are not used in the article.
