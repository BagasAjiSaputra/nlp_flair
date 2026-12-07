# Flowchart Sistem Normalisasi Teks Komentar Media Sosial (FLAIR + KBBI)

```mermaid
flowchart TD
    A(["Mulai"]) --> B["Input Komentar Media Sosial<br/>(Contoh: 'sy blm mkn dr pagi')"]
    B --> C["Preprocessing &amp; Tokenisasi<br/>Normalisasi huruf berulang, bersihkan noise, pecah token w1..wn"]
    C --> E{"Cek KBBI V &amp; Imbuhan:<br/>Apakah token wi Kata Baku?"}
    E -- "Ya (Baku KBBI)" --> F["Pertahankan Token wi<br/>(Status: Baku KBBI)"]
    E -- "Tidak (Singkatan / OOV / Tidak Baku)" --> G["Pembangkitan Kandidat KBBI<br/>Pola Konsonan + Levenshtein + Redirect KBBI + IndoCollex/Alay"]
    G --> H["Hitung Skor Pola Huruf (S_ejaan)<br/>&amp; Prior Kamus (S_kamus)"]
    H --> I["Evaluasi Konteks Dua Arah FLAIR"]
    I --> J["FLAIR Forward CharLM (id-forward)<br/>Baca karakter kiri -> kanan<br/>Hitung P_fwd (Softmax)"]
    I --> K["FLAIR Backward CharLM (id-backward)<br/>Baca karakter kanan -> kiri<br/>Hitung P_bwd (Softmax)"]
    J --> L["Skor Konteks FLAIR<br/>S_flair = 0.5 * P_fwd + 0.5 * P_bwd"]
    K --> L
    L --> M["Hitung Skor Akhir Setiap Kandidat<br/>Skor = 0.50*S_flair + 0.30*S_ejaan + 0.20*S_kamus"]
    M --> N["Pilih Kandidat dengan Skor Tertinggi<br/>argmax(Skor Akhir)"]
    F --> O{"Masih Ada Token<br/>Berikutnya?"}
    N --> O
    O -- "Ya" --> E
    O -- "Tidak" --> P["Rekonstruksi Kalimat &amp; Gabung Klitika (-nya/-ku/-mu)"]
    P --> Q["Output Kalimat Baku KBBI + Detail Skor FLAIR + Ekspor Excel (.xlsx)"]
    Q --> R(["Selesai"])
```
