# Pra-registrasi eksperimen revisi JUITA (Desember 2026)

**Status:** DIBEKUKAN saat commit berkas ini, SEBELUM run pertama dan SEBELUM penilaian manusia baru.
Hash commit pembekuan dicatat di `raqa/RUNBOOK-REVISI-DES2026.md` dan di setiap manifest run (`commit`).
Setelah dibekukan, berkas ini hanya boleh diubah pada baris status ini. Setiap penyimpangan dicatat di
`raqa/HASIL-HITL-ABLASI.md` bagian 5 (Deviasi), dengan tanggal dan alasan.

Catatan kejujuran: rancangan ini ditulis SETELAH hasil run asli (prefix `abl`, `abl4b-*`, `abl8b-*`) dan
penilaian asli diketahui. Yang dipra-registrasi adalah run baru (prefix `rev`, `revfault`) dan penilaian manusia
baru (`raqa/review-rev/`). Analisis ulang log lama (`reanalysis/revision_dec2026.py`) adalah analisis post hoc dan
disebut begitu di naskah.

## A. Tujuan dan kaitan dengan komentar reviewer (keputusan editor 2 Des 2026)

| Komentar | Yang dijawab di sini |
|---|---|
| #2 agen pada seeded faults | Bagian E: agen (R-FULL) pada 25 fault, 3 ulangan |
| #4 run berulang | Semua lengan 3 ulangan; variabilitas dilaporkan per lengan |
| #5 aturan berhenti | Lengan R-PLANNER dan R-CHECK; `stopReason` memisahkan selesai dari stagnasi |
| #6, #7 independensi penilai, α rendah, adjudikasi | Bagian F: tiga penilai baru, prosedur tertulis, adjudikator independen |
| #9, #12 gate live, pengacakan | Lengan R-FULL, R-RULE, R-RAND (anggaran sama), R-NONE |
| #10 confound A1 | Lengan R-A1N (tanpa retrieval, c_act netral) |
| #13 penilaian 8B | Bagian F: seluruh 117 langkah unik 8B dinilai |
| #14 reprodusibilitas | Manifest mencatat versi Ollama, model, mesin, commit aplikasi |

## B. Kondisi tetap (sama untuk semua lengan)

- Aplikasi: SIMASIS commit `91db4a96c538661f886ba82e2e5768ec6cd64590`, instance lokal (`php artisan serve`),
  sama dengan run ulang Oktober 2026 (`raqa/runs/repeats-manifest.json`). Commit dicatat lewat `RAQA_APP_COMMIT`.
- Skenario: 17 skenario pra-registrasi `scenarios/prereg-ablation.json` ("in"); ground truth `scenarios/ground-truth.json`.
- Model `qwen3:4b` lewat Ollama; temperature 0, seed 42, `numCtx` 16384, think off; embedding `nomic-embed-text`.
- Retrieval (lengan beretrieval): semua sumber, BM25 + dense, RRF k = 60, 5 unit konteks.
- τ = 0.8; audit acak 5 % dengan seed 1 (di SEMUA lengan); reviewer = stub (terima bila c_t ≥ τ − 0.2), sama dengan run asli.
- Budget 8 langkah per skenario; batas waktu panggilan model 300000 ms; memori kosong terisolasi per run.
- Tiga ulangan per lengan (`--rep 3`), urutan: ulangan 1 semua lengan, lalu ulangan 2, lalu ulangan 3.

## C. Lengan (fase `revision` di `raqa/scripts/ablation-configs.js`)

| ID | Variabel yang diubah (selain itu = A0) |
|---|---|
| R-FULL | tidak ada (gate penuh = perilaku asli); juga acuan aplikasi bersih untuk Bagian E |
| R-RULE | `RAQA_GATE_MODE=rule`: eskalasi hanya oleh aturan self-referential |
| R-RAND | `RAQA_GATE_MODE=random`: eskalasi acak, peluang **0.5455**, seed 2026 + nomor ulangan |
| R-NONE | `RAQA_GATE_MODE=none`: tanpa eskalasi berbasis skor (audit 5 % tetap) |
| R-PLANNER | `RAQA_STOP_RULE=planner`: hanya `done=true` dari planner = selesai; langkah identik = stagnasi |
| R-CHECK | `RAQA_STOP_RULE=check`: completion check LLM pada pengulangan pertama (lihat C.2) |
| R-A1N | tanpa retrieval, `RAQA_NORET_NEUTRAL=1` (c_act = 1, bukan 0) |

**C.1 Laju R-RAND dibekukan:** 12/22 = 0.5455, yaitu jumlah langkah yang dieskalasi oleh skor (gate `reviewer`,
audit tidak dihitung) dibagi jumlah langkah LLM pada run A0 asli (`raqa/runs/abl-A0/results.json`). Pada
ulangan 4B (`abl4b-r2-A0`: 12/22, `abl4b-r3-A0`: 11/21) lajunya hampir sama.

**C.2 Completion check (R-CHECK):** pada pengulangan langkah identik pertama, model yang sama dengan parameter yang
sama menerima goal, konteks retrieval untuk kueri q_t yang sama dengan planner, dan daftar langkah yang sudah
dieksekusi, lalu mengembalikan `covered` dan `missingCriteria` (`src/agent.js`, `CHECK_PROMPT`). Bila `covered`:
PASS (`stopReason=check-covered`). Bila tidak: langkah ulang tidak dieksekusi, kriteria yang belum tercakup
diberikan sebagai `<hint>` pada usulan berikutnya, dan pengulangan berikutnya = stagnasi. Panggilan check memakai
budget langkah yang sama (8).

**C.3 Cara gate dibandingkan secara live.** Keempat lengan gate memakai reviewer stub yang sama. Akibatnya:
langkah yang dieskalasi dan c_t < 0.6 ditolak (skenario berhenti), sedangkan langkah yang tidak dieskalasi
langsung dieksekusi. Yang diukur adalah akibat hilir dari aturan eskalasi (lihat G.1), bukan kualitas reviewer.

## D. Verifikasi sebelum run (wajib lulus, dicatat di runbook)

1. `node scripts/verify-revision-wiring.js`: unit, aturan berhenti, dan pemutaran ulang 36 run asli lewat kode baru
   dengan pengaturan default (keputusan gate, selesai, verdict, jumlah langkah identik).
2. `node scripts/verify-ablation-wiring.js` (BASE_URL lokal): korpus dan retriever setiap lengan.

## E. Agen pada seeded faults (reviewer #2)

- Fault: 25 fault di `faults/faults.csv` (patch privat), diterapkan satu per satu pada commit aplikasi di atas
  (`faults/run-agent-faults.sh`), lengan R-FULL, 17 skenario, 3 ulangan per fault, prefix `revfault-<FID>`.
- Acuan bersih: tiga run R-FULL (`rev-r1..r3-R-FULL`) pada aplikasi tanpa fault.
- **Kandidat deteksi** fault F pada ulangan k: ada skenario s dengan verdict FAIL pada `revfault-F-rk-R-FULL`,
  dan s TIDAK FAIL pada satu pun dari tiga run acuan bersih.
- **Deteksi terkonfirmasi**: mayoritas tiga penilai baru (Bagian F, lembar `fault-sheet`) menilai kegagalan
  assertion itu disebabkan oleh fault (diberi deskripsi fault, langkah yang gagal, pesan galat, screenshot).
- **Endpoint utama E1**: fault terdeteksi bila terkonfirmasi pada ≥ 2 dari 3 ulangan. Sekunder: ≥ 1 ulangan.
- Dilaporkan atas 25 fault dan atas **fault dalam jangkauan** (ditetapkan sekarang, sebelum run): fault yang
  perilakunya diperiksa oleh kriteria yang ditandai TERJANGKAU di `prereg-ablation.json`:
  - F01 → S-AUTH-02 (submit kosong tetap di /login dengan pesan validasi);
  - F07 → S-AUTH-01 (input password bertipe password);
  - F14 → S-NEWS-06 (href tautan berbagi memuat URL artikel).
  Fault lain berada di halaman atau kriteria yang tidak terjangkau oleh 17 skenario (mis. F02 memerlukan kriteria
  "tidak memuat URL sendiri" yang ditandai tidak terjangkau; F03–F06, F08–F13, F15–F20, F25 di skenario OUT atau
  halaman yang tidak dikunjungi; F21 hanya di viewport ponsel; F22–F24 tidak punya kriteria di set IN).
- Proporsi deteksi dengan interval Clopper–Pearson 95 %. Perbandingan dengan suite skrip (8/25 terdeteksi,
  `results/metrics/fault-detection/per-fault.csv`) hanya deskriptif: set oracle keduanya berbeda.
- Alarm palsu: verdict FAIL pada skenario must-PASS di run aplikasi bersih (semua lengan), dilaporkan per lengan.

## F. Penilaian manusia baru (reviewer #6, #7, #13)

**F.1 Penilai.** Tiga penilai baru: bukan penulis, bukan P1–P4 pada `raqa/review/rater-ledger.csv`, belum pernah
melihat keluaran RAQA, berpengalaman minimal satu tahun di pengujian perangkat lunak. Satu adjudikator dengan
syarat yang sama, minimal tiga tahun pengalaman QA, tidak ikut menilai. Identitas disimpan penulis; di repo hanya kode
(N1–N3, ADJ).

**F.2 Prosedur independensi (disampaikan tertulis sebelum menilai).**
1. Paket dikirim sendiri-sendiri lewat email pribadi, bukan grup; waktu kirim dicatat.
2. Instruksi tertulis: kerjakan sendiri, jangan berdiskusi atau bertukar jawaban dengan siapa pun sampai
   semua penilai menyerahkan; penilai tidak diberi tahu siapa penilai lain.
3. Waktu pengerjaan 7 hari; tidak ada batas kurang dari satu hari.
4. File yang diterima di-hash (SHA-256) dan dicatat di `raqa/review-rev/rater-ledger.csv` (waktu terima, hash).
5. **Tidak ada file yang disisihkan karena isinya** (keseragaman atau kemiripan dengan penilai lain). File hanya
   dikembalikan untuk dilengkapi bila > 10 % sel penilaian kosong; pengembalian dicatat. Keseragaman dan
   kemiripan antar-penilai dilaporkan, tidak dipakai untuk menyaring.
6. Imbalan (bila ada) tidak bergantung pada isi jawaban.
7. Setelah menyerahkan, penilai mengisi pernyataan singkat (ya/tidak): mengerjakan sendiri; tidak berdiskusi;
   tidak melihat file penilai lain. Jawaban dicatat di ledger apa adanya.

**F.3 Item (paket buta, urutan diacak dengan seed 2026, satu kunci terpisah yang tidak dibagikan).**
- Langkah (`step-sheet`), dideduplikasi per `skenario|sidik jari langkah` (kunci sama dengan `export-review-items.js`):
  semua langkah unik dari (a) run asli `abl-*` (70 item, dinilai ulang), (b) ulangan 4B `abl4b-r2/r3` yang belum
  pernah dinilai (23 item), (c) seluruh ulangan 8B `abl8b-*` (117 item, termasuk 4 langkah S-AUTH-03),
  (d) semua run `rev-*`. Item yang sama di beberapa sumber dinilai sekali.
- Skenario (`scenario-sheet`): setiap himpunan assertion unik per skenario dari sumber yang sama (asli 22 item
  dinilai ulang).
- Fault (`fault-sheet`): setiap kandidat deteksi dari Bagian E (dinilai `caused_by_fault: yes/no/unsure`).
- Rubrik: `raqa/scripts/PANDUAN-REVIEWER.md` tanpa perubahan isi untuk lembar langkah dan skenario; aturan
  tambahan untuk lembar fault ada di `raqa/scripts/PANDUAN-REVIEWER-REVISI.md` (dibekukan bersama berkas ini).

**F.4 Agregasi.** Mayoritas tiga penilai (≥ 2 sama); `unsure` dihitung kosong, seperti analisis asli.

**F.5 Adjudikasi (reviewer #7).** Adjudikator memutuskan item yang dapat mengubah endpoint correct-oracle:
(a) item skenario dari run must-PASS yang selesai, bila keputusan "kriteria j tercakup" tidak bulat untuk salah
satu kriteria; (b) assertion pertama yang gagal pada run S-AUTH-03 yang berakhir FAIL, bila relevansi atau
kebenaran tidak bulat. Adjudikasi dilakukan pada DUA himpunan:
(i) **penilaian asli** (R1–R3): himpunannya sudah dapat ditentukan sekarang, yaitu item skenario S004, S005, S006,
S007, S020, S021 dan langkah L036 (`raqa/review-rev/adjudication-sheet-original.csv`); hasilnya dipakai untuk
Table III asli versi adjudikasi;
(ii) **penilaian baru** (N1–N3): himpunannya dihitung oleh `reanalysis/revision_runs_analysis.py` setelah ketiga
file diimpor (`raqa/review-rev/adjudication-sheet-new.csv`).
Adjudikator melihat item dan penilaian anonim (urutan diacak, tanpa kode penilai), lalu memberi satu keputusan
dengan alasan tertulis. Endpoint dilaporkan dua kali: mayoritas saja (utama) dan mayoritas + adjudikasi.

## G. Endpoint dan analisis

Semua analisis memakai `reanalysis/revision_runs_analysis.py` (ditulis sebelum run; bagian yang membutuhkan
penilaian baru membaca `raqa/review-rev/`). Estimasi dengan interval, bukan uji superioritas; interval
bootstrap per klaster skenario (10.000 resample, seed 2026) kecuali disebut lain.

**G.1 Gate live (R-FULL, R-RULE, R-RAND, R-NONE), digabung atas 3 ulangan:**
- Utama: jumlah langkah yang diterima TANPA review (gate `auto`) tetapi menurut mayoritas penilai baru
  tidak `accept` (galat penerimaan otomatis), dan jumlah eskalasi (biaya review).
- Sekunder: verdict FAIL palsu pada skenario must-PASS; keberhasilan otomatis; endpoint correct-oracle dan
  "semua kriteria tercakup" (definisi sama dengan naskah, `reanalysis/endpoints_and_trace.py`).
- Perbandingan: R-FULL vs masing-masing lengan lain, selisih per skenario-ulangan dengan interval bootstrap klaster.

**G.2 Aturan berhenti (R-FULL, R-PLANNER, R-CHECK):** distribusi `stopReason`; keberhasilan otomatis;
correct-oracle; proporsi skrip selesai yang mencakup semua kriteria; untuk R-CHECK, kesesuaian `covered` dari
completion check dengan penilaian mayoritas "full".

**G.3 Confound A1 (R-A1N vs A1 asli dan R-FULL):** keberhasilan otomatis, correct-oracle, eskalasi, alasan berhenti.
Bila R-A1N tetap jauh di bawah R-FULL, hasil A1 asli tidak hanya disebabkan oleh penalti c_act.

**G.4 Variabilitas run (reviewer #4):** per lengan, jumlah selesai per ulangan, rentang, dan jumlah skenario
dengan hasil sama di ketiga ulangan.

**G.5 Reliabilitas penilai baru:** Krippendorff α dan Gwet AC1 per dimensi dengan interval bootstrap; kesesuaian
mayoritas baru dengan mayoritas asli pada 70 + 22 item yang dinilai ulang (dilaporkan apa adanya, apa pun hasilnya).

**G.6 8B (reviewer #13):** proporsi langkah 8B yang `accept` dan galat penerimaan otomatis gate pada langkah 8B.

## H. Yang tidak boleh dilakukan

Mengubah lengan, laju, seed, skenario, kriteria deteksi, atau aturan agregasi setelah run pertama; menyisihkan
file penilai karena isinya; menimpa folder run atau penilaian lama; mengklaim "reliable", "deterministik",
retrieval "meningkatkan" keberhasilan, atau kolaborasi manusia–agen yang terukur (aturan repo nomor 7).
