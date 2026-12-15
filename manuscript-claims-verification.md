# Verifikasi klaim naskah JUITA terhadap data di repo

> **Versi revisi (Desember 2026).** Judul final naskah revisi ditentukan penulis dan tidak dicatat di sini. Klaim baru dan penomoran tabelnya ada di bagian "Naskah revisi (Desember 2026)" di
> akhir berkas ini. Bagian-bagian di bawah memakai penomoran tabel versi Oktober 2026; angkanya tetap berlaku.

Naskah: **"Offline Human Review Reveals Overstated Success and Confidence Signals in an LLM Web Testing Agent"**
(versi JUITA, 27 Oktober 2026, dengan uji ketahanan). Dokumen ini menggantikan verifikasi lama untuk draf JSC (yang masih memakai 5 fault,
"6 dari 19 test" dan "5 penyebab"; angka-angka itu sudah tidak berlaku).

Setiap baris menyebut angka di naskah, sumbernya, dan perintah untuk mengecek ulang. Semua perintah dijalankan dari
akar repo kecuali disebut lain; semuanya dijalankan ulang pada 27 Oktober 2026 dan hasilnya sama dengan naskah.

Perintah ringkas:

```bash
python3 -I reanalysis/baseline_mcnemar.py
node raqa/scripts/h0-failure-classification.js analyze raqa/review/h0-sheet-R2.csv
(cd raqa && node scripts/analyze-hitl.js --baseline A0)          # menulis raqa/review/analysis.md/json
python3 -I reanalysis/endpoints_and_trace.py .                   # Tabel III + asal status selesai
(cd reanalysis && python3 -I gate_irr_reanalysis.py .. reanalysis.json && python3 -I make_fig2.py)
python3 -I reanalysis/repeats_unique.py . reanalysis/repeats_unique.json   # uji ketahanan
```

## Abstrak

| Klaim | Nilai | Sumber | Status |
|---|---|---|---|
| Suite dijalankan 10 kali; 25 fault; 6 konfigurasi; 17 skenario; 3 penilai; 70 langkah; 22 skrip | sesuai | `results/runs/baseline*/k01..k10`, `faults/faults.csv`, `raqa/runs/abl-manifest.json`, `raqa/review/KEY-jangan-dibagikan.json` | ✅ |
| Flaky 11,88% staging, 0,99% lokal | 12/101, 1/101 | `results/metrics/baseline/summary.json`, `results/metrics/baseline-local/summary.json` | ✅ |
| 8 dari 25 fault | 8/25 | `results/metrics/fault-detection/summary.json` | ✅ |
| Hanya satu atau dua dari 17 skenario semua kriterianya tercakup | 1 (A0–A3, A6), 2 (A7) | `endpoints_and_trace.py` | ✅ |
| Tidak ada konfigurasi yang menemukan cacat nyata | 0 dengan oracle benar | `endpoints_and_trace.py`, `appendix/verified_success_trace.csv` | ✅ |
| κ = 0,905 pada 21 langkah A0 | 0,905 | `reanalysis/reanalysis.json` → `gate_variants.A0` | ✅ |
| κ = 0,747 pada 57 langkah unik; 4 dari 24 lolos-otomatis tidak diterima | 0,747; 4/24 | `reanalysis/table_iv_unique.json` | ✅ |
| Tiga sinyal tanpa aturan: κ = −0,059 | −0,059 | `table_iv_unique.json` | ✅ |

## Method

| Klaim | Nilai | Sumber | Status |
|---|---|---|---|
| 31 skenario, 30 tanpa akun, 101 test | 30 skenario, 101 test | `summary.json` (`scenarios.total`, `tests.total`) | ✅ |
| 1.010 eksekusi per deployment | 101 × 10 | `results/runs/baseline/`, `baseline-local/` | ✅ |
| McNemar eksak berpasangan | p = 0,0034 (12 vs 1) | `baseline_mcnemar.py` | ✅ |
| 20 fault baru di 4 kategori + 5 cacat historis; tiap fault 3 run | sesuai | `faults/faults.csv`, `results/runs/fault-F01..F25/` | ✅ |
| Korpus: katalog 31, trace 101, catatan cacat 6 | 31 / 101 / 6 | `raqa/runs/abl-A0/summary.json` → `corpus` | ✅ |
| RRF, w_r = 0,5, κ = 60, top-5; Qwen3 4B, temperature 0, seed 42 | sesuai | `raqa/src/config.js`, `raqa/src/retrieval.js`, `summary.json` | ✅ |
| Setiap skenario mulai dari halaman tetap sesuai fitur | `startPath` | `raqa/scripts/run-scenarios.js` (`START_PATH_BY_FEATURE`, `START_PATH_BY_ID`) | ✅ |
| Berhenti bila planner menyatakan selesai, bila langkah yang diterima diulang, atau setelah 8 langkah | sesuai | `raqa/src/agent.js` (`runScenario`), `maxSteps: 8` | ✅ |
| Persamaan (3) c_act, termasuk U_t tidak kosong | sesuai | `agent.js` baris `const cAct = ...` | ✅ |
| S(ℓ) = 0,5φ_hist − 0,3φ_str − 0,2φ_vol; φ_str = min(1, (m − 1)/4) | sesuai | `raqa/src/locatorScore.js` | ✅ |
| φ_hist dari locator yang berhasil di run yang sama | memori per konfigurasi, `--no-persist` | `raqa/scripts/run-ablation.js` | ✅ |
| Aturan self-referential, Persamaan (5), ada sebelum semua run | ada sejak commit `939fb70` (22 Sep 2026); aktif di pilot `raqa-v3` | `git log -S selfReferential -- raqa/src`; `raqa/runs/raqa-v3/results.json` | ✅ |
| τ = 0,8; audit 5% dengan seed; stub menerima bila c_t ≥ τ − 0,2 | sesuai | `raqa/src/config.js` (`auditSeed: 1`), `raqa/src/stubReviewer.js` | ✅ |
| Sumber QA docs dan verdict reviewer aktif tetapi kosong | korpus hanya 3 sumber terisi | `summary.json` → `sources`, `corpus` | ✅ |
| Uji ketahanan tidak dipra-registrasi: 2 run tambahan 4B dan 3 run 8B, batas 5 menit per panggilan model; 16 dari 510 skenario dikeluarkan karena halaman awal gagal dimuat | sesuai | `raqa/runs/repeats-manifest.json`, `reanalysis/repeats_unique.json` → `infra_errors` (4B 6, 8B 10) | ✅ |
| Commit aplikasi 91db4a96; pre-registrasi 23 Sep 2026 21.45 WIB sebelum run pertama | `9a71508` 21:45:36 +0700; A0 selesai 21:54:54 WIB | `git log 9a71508`; `raqa/runs/abl-A0/summary.json` → `generatedAt` | ✅ |
| 102 episode, 133 kemunculan, 70 langkah unik, 30 episode berskrip, 22 skrip unik | sesuai | `KEY-jangan-dibagikan.json` (`steps`, `occurrences`, `scenarios[].runs`) | ✅ |
| Dua berkas awal satu penilai disisihkan; 65 dari 70 jawaban sama; satu berkas lain disisihkan | sesuai catatan penulis | Belum ada ledger di repo (rencana: `raqa/review/rater-ledger.csv`) | ⚠️ perlu ledger |

## Result and Discussion

| Klaim | Nilai | Sumber | Status |
|---|---|---|---|
| Tabel I (50/39/12 dan 82/18/1; skenario 20,00% dan 3,33%) | sesuai | `summary.json` (`scenarios.flaky` 6/30 dan 1/30) | ✅ |
| Tabel II; κ = 0,648 (16 dari 19); 5 test produk, 4 penyebab; 13 cacat test; 1 timing | sesuai | `h0-failure-classification.js`, `raqa/review/h0-final-overrides.csv` | ✅ |
| Fault per kategori 1/3, 4/7, 2/5, 0/5, 1/5; Wilson 17,2–51,6% | sesuai | `fault-detection/summary.json` → `byCategory` | ✅ |
| Tabel III (semua kolom) | sesuai | `analysis.md` Tabel A1 dan A1-S; `endpoints_and_trace.py` | ✅ |
| Ke-26 penyelesaian berasal dari aturan pengulangan; planner tidak pernah menyatakan selesai | 26/26; 0/133 | `endpoints_and_trace.py` (baris terakhir output) | ✅ |
| A6 gagal di S-AUTH-03 karena assertion "clear" pada field kosong | sesuai | `appendix/verified_success_trace.csv` (baris A6, S-AUTH-03), `raqa/runs/abl-A6/results.json` | ✅ |
| 33,3–45,8% langkah tidak relevan; 11/21 vs 7/15 diterima | sesuai | `analysis.md`; `endpoints_and_trace.py` | ✅ |
| A0: 10 dari 21 ditolak, semua dieskalasi; cakupan 10/21; galat 0/10 (CP 0–30,8%); 0,811 bila audit = eskalasi | sesuai | `reanalysis.json` → `gate_variants.A0`, `A0_legacy_audit_as_escalated` | ✅ |
| Peluang acak 3,1 × 10⁻⁵ (A0) | 3,12 × 10⁻⁵ | `reanalysis.json` → `random_budget_matched` | ✅ |
| c_orc = 1 pada 133 kemunculan; c_act = 1 kecuali satu langkah A2; 6 nilai c_t | sesuai | `reanalysis.json` → `signal_variation`, `distinct_c_t` | ✅ |
| A0: 10 eskalasi dari aturan self-ref (semua ditolak), 2 dari c_loc | sesuai | `reanalysis.json` → `cause_vs_human.A0` | ✅ |
| Aturan aktif 47 kali di luar A1, semua `expectAttribute`, tidak ada yang diterima mayoritas (42 ditolak, 5 diedit) | 47 | `reanalysis.json` → `selfref_types`, `cause_vs_human` | ✅ |
| Tabel IV (semua baris) dan CI bootstrap [0,474; 0,961] dan [−0,243; 0,047] | sesuai | `reanalysis/table_iv_unique.json` | ✅ |
| Peluang acak 1,1 × 10⁻⁸ (57 langkah unik) | 1,11 × 10⁻⁸ | `table_iv_unique.json` → `random_budget_matched` | ✅ |
| Ambang: A0 sama untuk τ di (0,3; 0,925], κ 0,717–1,0; 57 langkah unik sama untuk τ di (0,7; 0,925], τ lebih rendah hanya meloloskan langkah yang diterima | sesuai | `reanalysis.json` → `tau_sweep.A0`; `table_iv_unique.json` → `tau_sweep` | ✅ (kalimat diperbaiki 27 Okt; versi 26 Okt belum membatasi ke A0) |
| Uji ketahanan 4B: 12–17 skenario per konfigurasi bernasib sama di tiga run; 59 langkah unik berlabel, κ gate penuh 0,756, tiga sinyal tanpa aturan −0,057 | sesuai | `raqa/review/analysis-repeats.md`; `reanalysis/repeats_unique.json` → `qwen3:4b.gate_unique_labelled` | ✅ |
| 8B: keberhasilan otomatis 56–80% (4B 24–40%) pada konfigurasi ber-retrieval; aturan self-ref 0 dari 454 langkah (4B 136 dari 340); gate meloloskan 84% | sesuai | `analysis-repeats.md`; `repeats_unique.json` → `signals`, `success` | ✅ |
| 8B menyatakan S-AUTH-03 lulus di 9 dari 15 run ber-retrieval, hanya dengan mengecek heading login; gate meloloskan dan aturan pengulangan menghentikan skenario | 9/15 | `repeats_unique.json` → `s_auth_03`; `raqa/runs/abl8b-r1-A0/results.json` | ✅ |
| Langkah 8B belum dinilai manusia | 0 dari 107 langkah unik sudah berlabel | `repeats_unique.json` → `qwen3:8b.unique_steps` | ✅ |
| Tabel V; Fleiss 0,479; κ berpasangan 0,754 / 0,380 / 0,355; R3 menerima 12 vs 34 dan 26; 5 langkah tanpa mayoritas | sesuai | `reanalysis.json` → `irr` | ✅ |
| Gambar 2 | identik dengan berkas naskah | `reanalysis/fig2_gate.png` | ✅ |
| Tabel VI berdasarkan teks lengkap empat makalah; Lim et al. hanya abstrak | sesuai catatan penulis | — | ⚠️ cek ulang bila teks lengkap Lim et al. bisa diakses |

## Hal yang belum bisa diverifikasi dari repo

1. **Ledger penilai** (jumlah orang unik, urutan pengiriman, siapa yang memutuskan eksklusi). Berkas yang disisihkan
   tidak ada di repo.
2. **Adjudikasi kebenaran ekspektasi** oleh pemeriksa independen belum dilakukan. Naskah sudah menyatakannya.
3. **Patch fault** tidak lagi ada di repo publik (dihapus dari seluruh riwayat 27 Oktober 2026), sehingga deteksi
   fault 8/25 hanya bisa dicek dari `results/` dan `faults/faults.csv`, bukan dijalankan ulang. Lihat `REPLICATION.md`.

## Naskah revisi (Desember 2026)

Penomoran di naskah revisi: Tabel I = keberhasilan otomatis dan yang didukung penilai (dulu Tabel III); Tabel II =
varian agen pada eksperimen revisi (baru); Tabel III = varian gate pada 57 langkah unik (dulu Tabel IV); reliabilitas
label manusia (dulu Tabel V) pindah ke Tabel S10 suplemen. Gambar 1 dan 2 dibuat `reanalysis/make_fig_revision.py`;
Tabel S7–S11 dibuat `reanalysis/make_supplementary_tables.py`.

Semua perintah di REPLICATION.md dijalankan ulang pada 15 Desember 2026 di salinan bersih berkas repo. Semua keluaran
angka sama; yang berbeda hanya stempel waktu di `raqa/review/analysis-repeats.json` dan byte gambar PNG lama.

Singkatan sumber: **RRA** = `reanalysis/revision_runs_analysis.json`; **RRA-b** =
`reanalysis/revision_runs_analysis_revb.json`; **RD** = `reanalysis/revision_dec2026.json`.

| Klaim | Nilai | Sumber | Status |
|---|---|---|---|
| Eksperimen revisi dipra-registrasi sebelum run pertama; 7 varian × 3 run × 17 skenario | 357 run skenario | `raqa/PRAREG-REVISI-DES2026.md`; RRA → `part1_runs` | ✅ |
| Error infrastruktur dikeluarkan | 76 dari 357 (4, 6, 8, 9, 18, 16, 15) | RRA → `pooled.infra_errors` | ✅ |
| Penyelesaian R-FULL, R-RULE, R-RAND, R-NONE, R-PLANNER, R-CHECK, R-A1N | 16/47, 18/45, 14/43, 13/42, 0/33, 0/35, 15/36 | RRA → `pooled.automatic_pass`, `assessable` | ✅ |
| R-FULL per run | 6/17, 5/17, 5/13 | RRA → `R-FULL.per_rep` | ✅ |
| Aturan planner saja atau cek LLM: tidak ada yang selesai | 0 dari 68 (33 + 35) | RRA | ✅ |
| R-PLANNER berhenti karena stagnasi 11, ditolak 20; cek penyelesaian R-CHECK dipanggil 10 kali, tidak pernah "tercakup" | 11; 20; 0/10 | RRA → `stop_reasons`, `completion_checks`, `completion_checks_covered` | ✅ |
| Cek self-referential lolos otomatis | 0/27, 0/27, 12/26, 25/27, 0/19, 0/27, 0/16 | RRA → `self_ref_auto_accepted`, `self_ref_proposed` | ✅ |
| FAIL palsu pada skenario yang harus lulus (pembilang/penyebut; penyebut = episode must-PASS tanpa error infrastruktur) | 0/44, 0/42, 10/40, 22/39, 0/30, 0/32, 0/33 | RRA → `false_fail_must_pass` / `must_pass_assessable` (field `must_pass_assessable` ditambahkan pada 15 Desember 2026; logika tidak berubah, hanya mengeluarkan hitungan yang sudah ada) | ✅ |
| FAIL palsu, analisis tambahan revb (tidak dipra-registrasi) | R-FULL dan R-RULE 0/48; R-RAND 12/48; R-NONE 24/48 | `revision_runs_analysis_revb.json` → `false_fail_must_pass` / `must_pass_assessable` | ✅ |
| FAIL S-AUTH-03 (semua dari assertion pertama yang salah) | 0, 0, 2, 3, 0, 0, 3 | RRA → `s_auth_03_fail`, `s_auth_03_fail_first_failing_step` | ✅ |
| Run ulang tanpa error infrastruktur (TIDAK dipra-registrasi), Tabel S11 | 18, 22, 19, 19, 0, 0, 21 dari 51 | RRA-b | ✅ |
| Agen pada 25 fault; 3 fault dalam jangkauan | 0/25 (0–13,7%); 0/3 (0–70,8%) | RRA → `part2_ratings.faults`, `part1_runs.faults.in_scope` | ✅ |
| Dua kandidat deteksi, masing-masing hanya di satu run, dinilai bukan akibat fault | 2 × "no" | RRA → `candidate_majority`, `faults_with_candidate_in_ge2_reps` | ✅ |
| Putaran penilaian baru: α keputusan, relevansi, kebenaran nilai | −0,277; −0,212; −0,267 | RRA → `irr_alpha`; `raqa/HASIL-HITL-ABLASI.md` bagian 5 | ✅ (rating tidak dipakai untuk kesimpulan) |
| Variasi antar-run 4B: A0 5/17 dan A7 6/17 tiap run; rentang terbesar 10,7 poin (A6) | sesuai | RD → `R4_run_to_run` | ✅ |
| Interval Newcombe A3 dan A6 terhadap A0 | −12,9 s.d. 12,9 poin | RD → `R11_paired_correct_oracle_vs_A0` | ✅ |
| Gate acak sadar-skenario (57 langkah unik) | rata-rata 26,45; rentang 25–28; p = 0,0015 | RD → `R12_scenario_aware_random_gate` | ✅ |
| Sapuan τ pada 57 langkah unik: cakupan, galat, κ | 47,4→31,6%; 14,8→22,2%; 0,858→0,509 | RD → `R8_tau_sweep`, `R8_decision_regions_unique` | ✅ |
| Contoh langkah menurut kelompok | 20, 4, 29, 3 | RD → `R16_group_sizes` | ✅ |
| 17 skenario dipakai, 14 dikeluarkan beserta alasannya | 17; 14 | `appendix/scenario_selection.csv` | ✅ |

Yang tidak dapat diverifikasi dari repo: pernyataan etika dan persetujuan penilai (keterangan penulis), alasan pemilihan
τ = 0,8 (tidak tercatat), dan similarity naskah.

### Koreksi penandaan aturan self-referential (15 Desember 2026, atas izin penulis)

Skrip analisis semula menyimpulkan penanda aturan dari skor tercatat (c_t = 0 dengan ketiga skor positif) dan
melewatkan satu langkah A2 (L067, `placeholder='placeholder'`, c_act = 0). Kini penanda diterapkan pada isi langkah,
sama dengan `raqa/src/agent.js`. Semua perintah REPLICATION.md dijalankan ulang; hanya angka di bawah ini yang berubah.
Tabel I, Tabel II, gate penuh, tiga sinyal tanpa aturan, A0, dan seluruh hasil run revisi sama seperti sebelumnya.

| Klaim | Sebelum | Sesudah | Sumber |
|---|---|---|---|
| Aturan saja, 57 langkah unik: κ; recall eskalasi; galat lolos-otomatis [CP 95%]; cakupan | 0,824; 29/34; 5/28 = 17,9% [6,1; 36,9]; 49,1% | 0,858; 30/34; 4/27 = 14,8% [4,2; 33,7]; 47,4% | `table_iv_unique.json` |
| Langkah unik self-referential; ditolak / diminta edit | 29; 25 / 4 | 30; 25 / 5 | `audit_nov2026.json` → `n_unique_selfref`; `reanalysis.json` |
| Kemunculan di luar A1 | 46 | 47 | `reanalysis.json` → `cause_vs_human` |
| 4B: langkah self-referential dari 340 | 133 | 136 | `repeats_unique.json` → `signals` |
| AUROC tiga sinyal pada langkah di luar aturan | 0,443 (28 langkah) | 0,304 (27 langkah) | `audit_nov2026.json` → `signals_unique57_without_selfref_steps` |
| Aturan + c_loc pada 57 langkah unik: κ | 0,712 | 0,747 (sama dengan gate penuh) | `fig_data.json` |
| Kelompok contoh "dieskalasi oleh aturan, tidak diterima" | 29 | 30 | `revision_dec2026.json` → `R16_group_sizes` |
| Aturan saja pada 4B, 59 langkah berlabel: κ; galat | 0,830; 5/29 | 0,863; 4/28 | `repeats_unique.json` |
| Aturan saja, gabungan kemunculan (112): κ | 0,874 | 0,892 | `raqa/review/analysis.md` (Tabel H3-K) |
