# Runbook eksperimen revisi JUITA (Desember 2026)

Rencana yang dibekukan: `raqa/PRAREG-REVISI-DES2026.md`. Deviasi sebelum run (2 penilai + 1 adjudikator, cakupan item)
dicatat di `raqa/HASIL-HITL-ABLASI.md` bagian 5. Berkas ini adalah urutan perintah dan log status;
boleh diperbarui (status, hash, catatan), tetapi tidak mengubah rancangan.

## Status

| Langkah | Status | Catatan |
|---|---|---|
| 0. Kit + pra-registrasi di-commit | selesai (lokal) | hash pembekuan: `b63041f` (terbukti publik setelah di-push) |
| 1. Verifikasi offline dan wiring | belum | |
| 2. Run revisi `rev` (7 lengan × 3) | belum | perkiraan 4–6 jam (run 4B Okt 2026: 8–14 menit per lengan) |
| 3. Run fault `revfault` (25 × 3) | belum | perkiraan 13–16 jam; boleh dicicil per fault |
| 4. Paket penilaian dibuat dan dikirim | belum | |
| 5. Tiga file penilai diimpor | belum | |
| 6. Adjudikasi (asli + baru) | belum | |
| 7. Analisis dan angka naskah | belum | |

## 0. Persiapan (sekali)

- Mesin: catat apa adanya; manifest merekam OS, CPU, RAM, versi Node, versi Ollama, dan digest model.
- `ollama pull qwen3:4b` dan `ollama pull nomic-embed-text` (pakai tag yang sama dengan run asli; jangan update model
  di tengah eksperimen). Jalankan `ollama list` dan simpan keluarannya di catatan langkah 1.
- Aplikasi SIMASIS lokal pada commit `91db4a96c538661f886ba82e2e5768ec6cd64590` (salinan beku seperti run Oktober),
  `PHP_CLI_SERVER_WORKERS=4 php artisan serve` (mengurangi error infrastruktur yang muncul pada run Oktober).
- `raqa/.env`: `BASE_URL=http://127.0.0.1:8000`, `RAQA_ARTICLE_PATH=<path artikel yang sama dengan run Oktober>`.
- Repo bersih (`git status` kosong) agar manifest mencatat `workingTreeDirty: 0`.

## 1. Verifikasi (wajib lulus sebelum run)

```bash
cd raqa && npm ci
node scripts/verify-revision-wiring.js          # harus: SEMUA ... PEMERIKSAAN LULUS (termasuk putar ulang 36 run asli)
BASE_URL=http://127.0.0.1:8000 node scripts/verify-ablation-wiring.js
```

## 2. Run revisi pada aplikasi bersih

```bash
cd raqa
export BASE_URL=http://127.0.0.1:8000 RAQA_LLM_TIMEOUT_MS=300000 RAQA_APP_COMMIT=91db4a96c538661f886ba82e2e5768ec6cd64590
node scripts/run-ablation.js --phase revision --ids prereg --max-steps 8 --rep 3 --prefix rev
```

Hasil: `raqa/runs/rev-r{1,2,3}-{R-FULL,...,R-A1N}/` dan `raqa/runs/rev-manifest.json`. Bila terputus, jalankan
perintah yang sama dengan `--configs` untuk lengan yang belum ada (folder yang sudah ada tidak akan ditimpa; manifest
dilanjutkan). Jangan menjalankan ulang lengan yang sudah selesai; error infrastruktur dilaporkan apa adanya.

## 3. Agen pada aplikasi ber-fault

```bash
APP_DIR=/path/ke/erapor-ppi27 PATCH_DIR=/path/ke/faults/patches BASE_URL=http://127.0.0.1:8000 \
RAQA_LLM_TIMEOUT_MS=300000 bash faults/run-agent-faults.sh            # semua F01..F25
# atau dicicil, mis. fault dalam jangkauan dulu:  bash faults/run-agent-faults.sh F01 F07 F14
```

Skrip berhenti bila repo aplikasi tidak bersih sebelum mulai atau setelah revert.
`APP_DIR` harus salinan atau worktree terpisah pada commit `91db4a96` (bukan repo pengembangan) dan server di
`BASE_URL` harus dijalankan dari folder itu; skrip memeriksa keduanya serta semua patch sebelum mulai.
`DRY_RUN=1` menjalankan pemeriksaan saja. Patch F01–F05 dibuat ulang dan diperiksa kesetaraannya
(lihat `raqa/HASIL-HITL-ABLASI.md` bagian 5).

## 4. Paket penilaian (setelah langkah 2 dan 3 selesai)

```bash
cd raqa
node scripts/export-review-revision.js --prefixes abl,rev-r1,rev-r2,rev-r3   # raqa/review-rev/paket/ + KEY (jangan dibagikan)
python3 scripts/rev-xlsx.py build --code N1
python3 scripts/rev-xlsx.py build --code N2
```

Kirim ke setiap penilai, **sendiri-sendiri lewat email pribadi**: `Penilaian-N<k>.xlsx`, folder `paket/shots/`,
`scripts/PANDUAN-REVIEWER.md`, `scripts/PANDUAN-REVIEWER-REVISI.md`. Catat waktu kirim. Jangan kirim KEY, jangan
memakai grup, jangan memberi tahu siapa penilai lain.

## 5. Impor file penilai

```bash
python3 scripts/rev-xlsx.py import Penilaian-N1.xlsx --code N1 --received 2026-12-..T..:..
```

Kode keluar 2 = lebih dari 10 % sel kosong: kembalikan sekali untuk dilengkapi (tercatat di ledger), lalu impor ulang
file yang dilengkapi dengan `--accept-incomplete` bila masih ada yang kosong. File tidak pernah disisihkan karena isinya.

## 6. Adjudikasi

- Penilaian asli: kirim `raqa/review-rev/adjudication-sheet-original.csv` (7 item; sudah dibuat dan dibekukan).
- Penilaian baru: jalankan langkah 7 sekali; skrip menulis `raqa/review-rev/adjudication-sheet-new.csv`.
- Adjudikator mengisi kolom keputusan dan `reason`; simpan hasilnya sebagai `adjudication-original.csv` dan
  `adjudication-new.csv` di `raqa/review-rev/`.

## 7. Analisis

```bash
python3 -I reanalysis/revision_runs_analysis.py          # -> reanalysis/revision_runs_analysis.json
python3 -I reanalysis/revision_dec2026.py                # analisis post hoc log lama (τ, pengacakan per skenario, Fig. 2)
```

Setelah analisis: jalankan ulang semua perintah di `REPLICATION.md` (aturan repo nomor 9) dan tambahkan klaim baru ke
`manuscript-claims-verification.md` sebelum angka masuk naskah.
