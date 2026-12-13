# Flowchart Sistem Normalisasi Teks (FLAIR + KBBI)

Versi ringkas dan mudah dipahami untuk presentasi tugas akhir.

```mermaid
flowchart TD
    A(["Mulai"]) --> B["Input Komentar Media Sosial<br/>Contoh: 'sy blm mkn'"]
    B --> C["1. Rapikan &amp; Pecah Kata<br/>Rapikan huruf berulang (bgttt -> bgt), pecah per kata"]
    C --> D{"Cek Kamus KBBI:<br/>Apakah kata sudah baku?"}

    D -- "Ya (Baku)" --> E["Pertahankan Kata Asli"]
    D -- "Tidak (Singkatan / Gaul)" --> F["2. Cari Kandidat KBBI<br/>Cocokkan pola huruf &amp; kamus (mkn -> makan, makin, makna)"]
    F --> G["3. Cek Konteks 2 Arah (FLAIR)<br/>Forward (kiri -> kanan) &amp; Backward (kanan -> kiri)"]
    G --> H["4. Pilih Kata Terbaik<br/>Gabungkan skor konteks FLAIR + kemiripan huruf"]

    E --> I["5. Susun Kalimat Baku KBBI<br/>Contoh hasil: 'saya belum makan'"]
    H --> I
    I --> J["Output Teks Baku &amp; Simulasi Excel (.xlsx)"]
    J --> K(["Selesai"])
```
