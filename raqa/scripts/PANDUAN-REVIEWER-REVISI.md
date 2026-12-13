# Panduan Penilai — Tambahan untuk Penilaian Revisi (Desember 2026)

Panduan ini melengkapi `PANDUAN-REVIEWER.md`. Aturan menilai langkah (Bagian A) dan skenario (Bagian B) **sama
persis** dengan panduan itu. Yang baru: lembar C (fault), aturan kerja mandiri, dan pernyataan setelah selesai.

## Aturan kerja (mohon dibaca sebelum mulai)

1. **Kerjakan sendiri.** Jangan berdiskusi, bertanya jawaban, atau bertukar file dengan siapa pun sampai Anda
   menyerahkan file. Anda tidak diberi tahu siapa penilai lain, dan mohon tidak mencari tahu.
2. **Waktu: 7 hari** sejak paket diterima. Boleh dikerjakan dalam beberapa sesi.
3. Tidak ada jawaban "benar" yang kami harapkan. File **tidak** akan ditolak karena isi jawabannya, termasuk bila
   mirip atau berbeda dengan penilai lain. File hanya dikembalikan bila lebih dari 10 % sel penilaian masih kosong.
4. Bila ragu, gunakan `unsure` (lembar A dan C) dan tulis alasannya di `comment`.
5. Imbalan (bila ada) tidak bergantung pada isi jawaban.
6. Bahan berasal dari portal publik dan halaman login. Tidak ada data pribadi santri, asatidz, atau orang tua.

## Bagian C — Menilai kegagalan pada aplikasi yang sengaja diberi cacat (`fault-sheet`)

Setiap baris berisi satu **cacat yang sengaja disuntikkan** ke aplikasi (`fault_description`) dan satu langkah
pengujian yang **gagal** saat aplikasi bercacat itu diuji (`failed_step`, `error_message`, screenshot).

Isi `caused_by_fault_yes_no_unsure`:
- `yes`: kegagalan langkah ini **disebabkan oleh cacat tersebut**: langkah memeriksa perilaku yang dirusak
  oleh cacat, dan pesan galat sesuai dengan perilaku yang rusak.
- `no`: kegagalan tidak berkaitan dengan cacat (mis. langkah memeriksa elemen lain, ekspektasi langkah sendiri
  salah, atau elemen tidak ditemukan karena nama yang dikarang).
- `unsure`: tidak dapat dipastikan dari informasi yang ada.

Contoh. Cacat: *"Field password berubah dari type=password menjadi type=text"*. Langkah gagal: *Check that textbox
"Password" has attribute type containing "password"*, pesan: *Atribut type="text" tidak memuat "password"* → `yes`.
Langkah gagal: *Check that heading "Masuk" is visible* dengan pesan *timeout* → `no`.

## Setelah selesai

Isi tiga pernyataan di sheet `Petunjuk` dengan jujur (`ya` atau `tidak`):
1. Saya mengerjakan penilaian ini sendiri.
2. Saya tidak berdiskusi tentang jawaban dengan penilai lain atau orang lain selama menilai.
3. Saya tidak melihat file penilaian orang lain.

Jawaban "tidak" tidak membuat file Anda ditolak; jawaban dicatat apa adanya agar pembaca naskah dapat menilai
independensi penilaian.
