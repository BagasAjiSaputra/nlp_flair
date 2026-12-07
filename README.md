# NusaBaku — Normalisasi Kata Tidak Baku pada Komentar Media Sosial (FLAIR × KBBI)

Aplikasi tugas akhir mata kuliah **Natural Language Processing (NLP)** menggunakan **Next.js (TypeScript)** + **Python FastAPI (`venv`)**, algoritma **FLAIR (`id-forward` & `id-backward`)**, dan pendekatan leksikon resmi **KBBI V + IndoCollex + Colloquial Indonesian Lexicon**.

## Struktur Proyek

```text
nlp/
├── backend/
│   ├── .venv/                       # Python 3.12 virtual environment (CPU-only PyTorch + Flair)
│   └── app/
│       ├── lexicon.py               # KBBI V (71rb+ kata), imbuhan, skeleton konsonan, IndoCollex & Kamus Alay
│       ├── flair_normalizer.py      # Mesin normalisasi Bidirectional FLAIR (id-forward & id-backward)
│       ├── excel_export.py          # Generator Simulasi Excel (.xlsx) dengan rumus Excel aktif
│       └── main.py                  # FastAPI REST API
├── frontend/                        # Aplikasi Web Next.js 16 (App Router)
├── data/                            # Dataset publik (kbbi_v.csv, colloquial-indonesian-lexicon.csv, IndoCollex)
├── docs/
│   ├── flowchart.md                 # Diagram Mermaid alur kerja sistem
│   ├── flowchart_normalisasi_flair_kbbi.svg
│   └── simulasi_perhitungan_flair_kbbi.xlsx
└── start.sh                         # Skrip satu perintah menjalankan Backend + Frontend
```

## Cara Menjalankan Demo (1 Perintah)

```bash
./start.sh
```

Atau jalankan terpisah di 2 terminal:

1. **Backend Python FastAPI (`port 8000`)**:
```bash
cd backend
source .venv/bin/activate
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

2. **Frontend Next.js (`port 3000`)**:
```bash
cd frontend
npm run dev
```

Lalu buka `http://localhost:3000` di browser.

## Ringkasan Algoritma untuk Presentasi Dosen

1. **Preprocessing & Tokenisasi**: Menormalisasi huruf berulang (`bgttt -> bgt`), membersihkan noise, dan memecah kalimat menjadi token.
2. **Deteksi KBBI V & Morfologi**: Mengecek apakah token termasuk kata baku KBBI (termasuk kata berimbuhan/klitika seperti `pesanku`, `harganya`) atau singkatan/OOV/ragam cakapan.
3. **Pembangkitan Kandidat KBBI (`S_ejaan` & `S_kamus`)**:
   - Menggunakan indeks **Kerangka Konsonan** (*Consonant Skeleton* / *disemvoweling*, mis. `kmrn` → `kemarin`, `mkn` → `makan` / `makin` / `makna`), **Levenshtein Edit Distance**, **KBBI Redirect**, dan **IndoCollex + Kamus Alay**.
   - Rumus Kemiripan Pola Huruf:
     `S_ejaan = 0.45 * S_lev + 0.30 * S_subseq + 0.15 * S_skel + 0.10 * S_awal`
4. **Disambiguasi Konteks Dua Arah dengan FLAIR (`id-forward` & `id-backward`)**:
   - **Forward CharLM (`id-forward`)**: Membaca karakter dari kiri ke kanan sebelum token target dan menghitung log-probabilitas kandidat → dinormalisasi dengan Softmax menjadi `P_fwd`.
   - **Backward CharLM (`id-backward`)**: Membaca karakter dari kanan ke kiri sesudah token target dan menghitung log-probabilitas kandidat → dinormalisasi dengan Softmax menjadi `P_bwd`.
   - `S_flair = 0.5 * P_fwd + 0.5 * P_bwd`
5. **Skor Akhir Terbobot**:
   - `Skor Akhir = 0.50 * S_flair + 0.30 * S_ejaan + 0.20 * S_kamus`
   - Kandidat dengan skor akhir tertinggi dipilih sebagai kata baku KBBI.

