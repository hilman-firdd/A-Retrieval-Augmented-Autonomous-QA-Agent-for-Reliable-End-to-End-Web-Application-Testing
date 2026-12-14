#!/usr/bin/env python3
"""Lembar penilaian revisi (Des 2026; pra-registrasi raqa/PRAREG-REVISI-DES2026.md bagian F).

  python3 scripts/rev-xlsx.py build --code N1            # paket/Penilaian-N1.xlsx (dropdown, kolom nilai berwarna)
  python3 scripts/rev-xlsx.py import Penilaian-N1.xlsx --code N1 --received 2026-12-20T10:15

build  membaca review-rev/paket/{step,scenario,fault}-sheet.csv yang dibuat export-review-revision.js.
import memvalidasi nilai terhadap rubrik, menghitung sel kosong (aturan 10 %), menulis
       review-rev/ratings/{step,scenario,fault}-ratings-<code>.csv, dan menambah satu baris ledger
       (review-rev/rater-ledger.csv) berisi SHA-256 file, waktu terima, persentase kosong, dan pernyataan penilai.
       Tidak ada nilai yang diisi atau ditebak otomatis.
"""
import argparse
import csv
import datetime as dt
import hashlib
import os
import re
import sys
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

RAQA = Path(__file__).resolve().parent.parent
REV = Path(os.environ.get('RAQA_REV_DIR', RAQA / 'review-rev'))  # override hanya untuk uji
SHEETS = [  # (nama sheet, csv paket, csv keluaran, kolom penilaian)
    ('A-Langkah', 'step-sheet.csv', 'step-ratings', ['R1_relevance_0_1_2', 'R2_correct_yes_no_unsure', 'R3_decision_accept_edit_reject', 'comment']),
    ('B-Skenario', 'scenario-sheet.csv', 'scenario-ratings', ['covered_criteria_numbers', 'overall_full_partial_none', 'tautology_yes_no', 'comment']),
    ('C-Fault', 'fault-sheet.csv', 'fault-ratings', ['caused_by_fault_yes_no_unsure', 'comment']),
]
ALLOWED = {
    'R1_relevance_0_1_2': ['0', '1', '2'],
    'R2_correct_yes_no_unsure': ['yes', 'no', 'unsure'],
    'R3_decision_accept_edit_reject': ['accept', 'edit', 'reject'],
    'overall_full_partial_none': ['full', 'partial', 'none'],
    'tautology_yes_no': ['yes', 'no'],
    'caused_by_fault_yes_no_unsure': ['yes', 'no', 'unsure'],
}
DECL = [  # baris pada sheet Petunjuk
    (8, 'Saya bersedia penilaian ini dipakai (anonim) dalam penelitian (ya/tidak)'),
    (10, 'Saya mengerjakan penilaian ini sendiri (ya/tidak)'),
    (11, 'Saya tidak berdiskusi tentang jawaban dengan penilai lain atau orang lain selama menilai (ya/tidak)'),
    (12, 'Saya tidak melihat file penilaian orang lain (ya/tidak)'),
]
YELLOW = PatternFill('solid', fgColor='FFF2CC')
BOLD = Font(bold=True)


def cell_str(v):
    if v is None:
        return ''
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return str(v).strip()


def read_csv(p):
    with open(p, encoding='utf-8-sig', newline='') as f:
        r = csv.DictReader(f)
        return r.fieldnames, list(r)


def build(code):
    if not re.fullmatch(r'N[1-9]', code):
        sys.exit('Kode penilai harus N1..N9 (pra-registrasi F.1).')
    out = REV / 'paket' / f'Penilaian-{code}.xlsx'
    if out.exists():
        sys.exit(f'{out} sudah ada (tidak ditimpa).')
    wb = Workbook()
    ws = wb.active
    ws.title = 'Petunjuk'
    ws['A1'] = 'Penilaian langkah dan skrip pengujian SIMASIS (revisi, Desember 2026)'
    ws['A1'].font = Font(bold=True, size=13)
    ws['A3'], ws['B3'] = 'Kode penilai', code
    ws['A4'], ws['B4'] = 'Batas penyerahan', '7 hari sejak paket diterima'
    ws['A5'] = 'Baca PANDUAN-REVIEWER.md (Bagian A dan B) dan PANDUAN-REVIEWER-REVISI.md (aturan kerja dan Bagian C) sebelum mulai.'
    ws['A6'] = 'Isi hanya sel berwarna kuning. Gunakan pilihan pada dropdown. Kerjakan sendiri; jangan berdiskusi sampai Anda menyerahkan file.'
    dv = DataValidation(type='list', formula1='"ya,tidak"', allow_blank=True, showErrorMessage=True)
    ws.add_data_validation(dv)
    for row, text in DECL:
        ws.cell(row=row, column=1, value=text)
        c = ws.cell(row=row, column=2)
        c.fill = YELLOW
        dv.add(c)
    ws['A9'] = 'Isi tiga pernyataan berikut SETELAH selesai menilai:'
    ws['A9'].font = BOLD
    ws.column_dimensions['A'].width = 95
    ws.column_dimensions['B'].width = 14
    for sheet, src, _, cols in SHEETS:
        head, rows = read_csv(REV / 'paket' / src)
        s = wb.create_sheet(sheet)
        s.append(head)
        for c in s[1]:
            c.font = BOLD
        for r in rows:
            s.append([r.get(h, '') for h in head])
        for j, h in enumerate(head, start=1):
            letter = s.cell(row=1, column=j).column_letter
            s.column_dimensions[letter].width = 16 if h in cols or h == 'item_id' else 42
            if h in cols:
                for i in range(2, len(rows) + 2):
                    s.cell(row=i, column=j).fill = YELLOW
                if h in ALLOWED and rows:  # lembar kosong (mis. fault pada batch 1): tanpa dropdown
                    v = DataValidation(type='list', formula1='"' + ','.join(ALLOWED[h]) + '"', allow_blank=True, showErrorMessage=True,
                                       errorTitle='Nilai di luar rubrik', error='Pilih dari daftar.')
                    s.add_data_validation(v)
                    v.add(f'{letter}2:{letter}{len(rows) + 1}')
            if h == 'screenshot':
                for i in range(2, len(rows) + 2):
                    c = s.cell(row=i, column=j)
                    if c.value:
                        c.hyperlink = c.value
        for row in s.iter_rows(min_row=2):
            for c in row:
                c.alignment = Alignment(wrap_text=True, vertical='top')
        s.freeze_panes = 'B2'
    wb.save(out)
    print(f'{out} dibuat. Kirim bersama paket/shots/ dan kedua PANDUAN, sendiri-sendiri lewat email pribadi.')


def import_file(path, code, received, accept_incomplete):
    if not re.fullmatch(r'N[1-9]|ADJ', code):
        sys.exit('Kode penilai harus N1..N9.')
    raw = Path(path).read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    wb = load_workbook(path, data_only=True)
    pet = wb['Petunjuk']
    if cell_str(pet['B3'].value) != code:
        sys.exit(f'Kode di Petunjuk!B3 ({cell_str(pet["B3"].value)}) tidak sama dengan --code {code}.')
    decl = {row: cell_str(pet.cell(row=row, column=2).value).lower() for row, _ in DECL}
    if decl[8] != 'ya':
        print('PERINGATAN: persetujuan (B8) belum "ya". Data tidak boleh dipakai sampai persetujuan ada.')
    problems, empty, total, outputs = [], 0, 0, {}
    for sheet, src, dst, cols in SHEETS:
        ws = wb[sheet]
        rows = list(ws.iter_rows(values_only=True))
        head = [cell_str(h) for h in rows[0]]
        recs = [dict(zip(head, (cell_str(v) for v in r))) for r in rows[1:]]
        recs = [r for r in recs if r.get('item_id')]
        _, ref = read_csv(REV / 'paket' / src)
        if [r['item_id'] for r in recs] != [r['item_id'] for r in ref]:
            problems.append(f'{sheet}: daftar/urutan item_id berbeda dari paket (baris dihapus, ditambah, atau diurutkan ulang)')
        for r in recs:
            ncrit = len([x for x in r.get('acceptance_criteria', '').split('\n') if x.strip()])
            for c in cols:
                v = r.get(c, '')
                if c in ALLOWED:
                    v = v.lower()
                    r[c] = v
                    total += 1
                    if v == '':
                        empty += 1
                    elif v not in ALLOWED[c]:
                        problems.append(f'{sheet} {r["item_id"]} {c}="{v}"')
                if c == 'covered_criteria_numbers' and v:
                    if not re.fullmatch(r'\d+([,\s]+\d+)*', v):
                        problems.append(f'{sheet} {r["item_id"]} {c}="{v}" (harus nomor dipisah koma)')
                    elif any(int(x) < 1 or int(x) > ncrit for x in re.split(r'[,\s]+', v)):
                        problems.append(f'{sheet} {r["item_id"]} {c}="{v}" (skenario ini punya {ncrit} kriteria)')
        outputs[dst] = (['item_id'] + cols, [{k: r.get(k, '') for k in ['item_id'] + cols} for r in recs])
    if problems:
        print('NILAI/STRUKTUR DI LUAR RUBRIK (selesaikan bersama penilai, jangan ditebak):\n' + '\n'.join(problems))
        sys.exit(1)
    pct = 100 * empty / total if total else 0
    status = 'complete' if pct <= 10 else ('accepted_incomplete' if accept_incomplete else 'returned_incomplete')
    outdir = REV / 'ratings'
    for dst in outputs:
        if (outdir / f'{dst}-{code}.csv').exists():
            sys.exit(f'{outdir / f"{dst}-{code}.csv"} sudah ada; rating yang sudah diimpor tidak ditimpa (ledger tidak diubah).')
    REV.mkdir(parents=True, exist_ok=True)
    ledger = REV / 'rater-ledger.csv'
    new = not ledger.exists()
    with open(ledger, 'a', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        if new:
            w.writerow(['code', 'file_name', 'sha256', 'received_at', 'imported_at', 'empty_cells_pct', 'status',
                        'consent', 'decl_worked_alone', 'decl_no_discussion', 'decl_no_other_files'])
        w.writerow([code, Path(path).name, sha, received, dt.datetime.now().isoformat(timespec='seconds'), f'{pct:.1f}', status,
                    decl[8], decl[10], decl[11], decl[12]])
    if status == 'returned_incomplete':
        print(f'Sel kosong {pct:.1f} % > 10 %: KEMBALIKAN ke penilai untuk dilengkapi (dicatat di ledger). Rating belum ditulis.')
        sys.exit(2)
    outdir.mkdir(parents=True, exist_ok=True)
    for dst, (head, rows) in outputs.items():
        with open(outdir / f'{dst}-{code}.csv', 'w', encoding='utf-8', newline='') as f:
            w = csv.DictWriter(f, fieldnames=head)
            w.writeheader()
            w.writerows(rows)
    print(f'{code}: diimpor ({pct:.1f} % sel kosong, dianalisis sebagai data hilang). SHA-256 {sha[:16]}...')


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    b = sub.add_parser('build')
    b.add_argument('--code', required=True)
    i = sub.add_parser('import')
    i.add_argument('xlsx')
    i.add_argument('--code', required=True)
    i.add_argument('--received', required=True, help='waktu file diterima, mis. 2026-12-20T10:15 (dari email)')
    i.add_argument('--accept-incomplete', action='store_true', help='hanya setelah file dikembalikan sekali (pra-registrasi F.2.5)')
    a = ap.parse_args()
    if a.cmd == 'build':
        build(a.code)
    else:
        import_file(a.xlsx, a.code, a.received, a.accept_incomplete)


if __name__ == '__main__':
    main()
