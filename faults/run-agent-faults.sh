#!/bin/bash
# Eksperimen revisi JUITA (Des 2026), reviewer #2: AGEN RAQA (konfigurasi R-FULL = A0) pada aplikasi ber-fault.
# Pra-registrasi: raqa/PRAREG-REVISI-DES2026.md bagian E. Jalankan run acuan aplikasi BERSIH (rev-r1..r3, R-FULL)
# lebih dulu; deteksi dihitung terhadap acuan itu oleh reanalysis/revision_runs_analysis.py.
#
# Untuk tiap fault: pastikan repo aplikasi bersih -> git apply patch -> jalankan agen (17 skenario pra-registrasi,
# --rep 3) -> revert -> pastikan bersih lagi. Revert juga dijalankan bila skrip dihentikan (Ctrl-C) atau gagal.
#
#   APP_DIR=/path/ke/erapor-ppi27 PATCH_DIR=/path/ke/faults/patches BASE_URL=http://127.0.0.1:8000 \
#   RAQA_LLM_TIMEOUT_MS=300000 RAQA_ARTICLE_PATH=/portal/<slug> bash faults/run-agent-faults.sh [F01 F02 ...]
#
# Tanpa argumen: semua F01..F25. Prefix run: revfault-<FID> (folder raqa/runs/revfault-<FID>-r<k>-R-FULL).
set -uo pipefail

: "${APP_DIR:?set APP_DIR ke repo aplikasi SIMASIS (commit 91db4a96)}"
: "${PATCH_DIR:?set PATCH_DIR ke folder patch fault (privat, tidak ada di repo publik)}"
: "${BASE_URL:?set BASE_URL, mis. http://127.0.0.1:8000}"
REP="${REP:-3}"
E2E_DIR="$(cd "$(dirname "$0")/.." && pwd)"
FAULTS="${*:-F01 F02 F03 F04 F05 F06 F07 F08 F09 F10 F11 F12 F13 F14 F15 F16 F17 F18 F19 F20 F21 F22 F23 F24 F25}"

revert_app() {
  cd "$APP_DIR" || return
  git checkout -- .
  php artisan view:clear >/dev/null 2>&1 || true
  if [ -n "$(git status --short)" ]; then echo "PERINGATAN: repo aplikasi TIDAK bersih setelah revert!" >&2; git status --short >&2; return 1; fi
}
trap 'echo "Dihentikan -- revert aplikasi."; revert_app; exit 130' INT TERM

cd "$APP_DIR" || exit 1
if [ -n "$(git status --short)" ]; then echo "ABORT: repo aplikasi tidak bersih sebelum mulai." >&2; git status --short >&2; exit 1; fi
APP_COMMIT="$(git rev-parse HEAD)"
echo "Aplikasi: $APP_DIR @ $APP_COMMIT"

for F in $FAULTS; do
  echo ""; echo "=== FAULT $F : apply ==="
  cd "$APP_DIR" || exit 1
  if [ ! -f "$PATCH_DIR/$F.patch" ]; then echo "Patch $F tidak ada, dilewati (dicatat sebagai tidak dijalankan)." >&2; continue; fi
  if ! git apply "$PATCH_DIR/$F.patch"; then echo "GAGAL apply $F, dilewati." >&2; revert_app; continue; fi
  php artisan view:clear >/dev/null 2>&1 || true
  sleep 2

  echo "=== FAULT $F : agen R-FULL x$REP ==="
  cd "$E2E_DIR/raqa" || exit 1
  RAQA_FAULT_ID="$F" RAQA_APP_COMMIT="$APP_COMMIT+$F" \
    node scripts/run-ablation.js --phase revision --configs R-FULL --ids prereg --max-steps 8 --rep "$REP" --prefix "revfault-$F"
  RC=$?
  [ $RC -ne 0 ] && echo "run-ablation $F keluar dengan kode $RC (lanjut; cek log)." >&2

  echo "=== FAULT $F : revert ==="
  revert_app || { echo "ABORT: revert gagal pada $F; hentikan agar fault tidak bocor ke fault berikutnya." >&2; exit 1; }
done
trap - INT TERM
echo ""; echo "SELESAI. Analisis: python3 reanalysis/revision_runs_analysis.py"
