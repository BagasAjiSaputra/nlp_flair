# Alur Kerja Singkat Sistem (Normalisasi FLAIR × KBBI)

Dokumen ringkas untuk memahami kode Python dan menjawab pertanyaan dosen saat demo tatap muka.

---

## Gambaran Besar (4 Langkah)

Misal input komentar: **`"sy blm mkn dr pagi"`** vs **`"mkn hari mkn macet jln ini"`**.

### Langkah 1 — Preprocessing & Tokenisasi (`_prepare_tokens`)
1. Kalimat dipecah per kata dan tanda baca oleh `tokenize_with_spacing()`.
2. Kata dengan huruf berulang (`"bgttt"`, `"halloo"`) dirapikan oleh `reduce_elongation()`.
3. Angka reduplikasi (`"kata2"`) diubah menjadi tanda hubung (`"kata-kata"`) oleh `expand_numeric_reduplication()`.

### Langkah 2 — Cek Kamus KBBI V & Bangkitkan Kandidat (`lexicon.py`)
1. Setiap token dicek ke `LexiconManager.classify_token()`:
   - Jika valid di **KBBI V** (termasuk kata berimbuhan/klitika seperti `pesanku`) &rarr; status **`baku_kbbi`**, langsung dipertahankan.
   - Jika singkatan gaul / ejaan tidak baku / OOV &rarr; masuk ke `generate_candidates()`.
2. `generate_candidates()` mengumpulkan maksimal 6 kandidat baku KBBI dari:
   - Rujukan ejaan salah &rarr; benar KBBI (`analisa` &rarr; `analisis`, `apotik` &rarr; `apotek`).
   - Kamus publik IndoCollex & Kamus Alay (`slang_counts` + `data/slang_rules.json`).
   - **Indeks Kerangka Konsonan (`consonant_skeleton`)**: membuang vokal sehingga `"kmrn"` langsung cocok dengan `"kemarin"`, dan `"mkn"` memunculkan `["makan", "makin", "makna"]`.
   - **Jarak Edit Levenshtein (`levenshtein_distance`)**: menghitung berapa huruf yang berbeda agar ketahuan kemiripan ejaannya ($S_{\text{ejaan}}$).

### Langkah 3 — Penilaian Konteks Dua Arah FLAIR (`_score_candidates_bidirectional`)
Untuk setiap kandidat (mis. `makan`, `makin`, `makna`):
1. **Forward CharLM (`id-forward`)** membaca konteks **kiri &rarr; kanan** (mis. `"saya belum "`), lalu menghitung rata-rata log-probabilitas huruf kandidat + kata sesudahnya (`"dari"`).
2. **Backward CharLM (`id-backward`)** membaca konteks **kanan &rarr; kiri** (mis. `" dari pagi"` dibalik), lalu menghitung rata-rata log-probabilitas huruf kandidat + kata sebelumnya (`"belum"`).
3. Nilai log-probabilitas dikurangi `0.45 * unigram_baseline` (*PMI adjustment*) agar kata umum tidak mendominasi kata lain yang lebih pas secara konteks, lalu diubah ke peluang `[0..1]` dengan `_softmax()`.
4. Rata-rata kedua arah menjadi skor konteks FLAIR:
   $$S_{\text{flair}} = 0{,}5 \cdot P_{\text{fwd}} + 0{,}5 \cdot P_{\text{bwd}}$$

### Langkah 4 — Skor Akhir & Rekonstruksi Kalimat (`_score_token` & `_reconstruct_sentence`)
1. Hitung skor gabungan untuk setiap kandidat:
   $$\text{Skor Akhir} = 0{,}50 \cdot S_{\text{flair}} + 0{,}30 \cdot S_{\text{ejaan}} + 0{,}20 \cdot S_{\text{kamus}}$$
2. Kandidat dengan `Skor Akhir` tertinggi dipilih.
3. Dilakukan *Pass 2* selektif jika tetangga sebelah kanan berubah (membantu kasus beruntun seperti `"mkn hari mkn macet"`).
4. Klitika `"nya"` yang terpisah spasi (`"tmn nya"`) digabung menjadi `"temannya"`.

---

## Pembagian File Python (Biar Mudah Dicari saat Demo)
- `backend/app/lexicon.py` (~290 baris): cek KBBI V, imbuhan, kerangka konsonan, Levenshtein DP, dan kandidat.
- `backend/app/flair_normalizer.py` (~245 baris): preprocessing, pemanggilan `id-forward` & `id-backward`, Softmax, dan skor akhir.
- `backend/app/excel_export.py`: membuat file `.xlsx` 4 sheet dengan rumus Excel hidup (`=MAX`, `=EXP`, `=SUM`, `=IF`, `=INDEX/MATCH`).
- `backend/app/main.py`: endpoint REST API FastAPI untuk Next.js.
- `data/slang_rules.json`: daftar singkatan gaul dan aturan pemetaan cakapan &rarr; baku.

