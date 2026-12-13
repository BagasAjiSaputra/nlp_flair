# Analogi & Rumus Sederhana Normalisasi Teks (FLAIR + KBBI V)

Panduan singkat untuk memahami cara kerja sistem dan menjelaskannya dengan bahasa yang mudah dipahami saat presentasi atau tanya jawab dengan dosen.

---

## 1. Analogi Sederhana: "Petugas Kamus + 3 Juri Kalimat"

Bayangkan seseorang mengirim komentar Facebook yang banyak singkatannya, misalnya:

> **`"sy blm mkn dr pagi"`**

Bagaimana cara sistem menebak maksud kalimat tersebut menjadi Bahasa Indonesia baku? Bayangkan sistem bekerja seperti sebuah **tim beranggotakan Petugas Kamus dan 3 Juri**:

1. **Tahap Persiapan (Merapikan & Memotong Kata)**
   Komentar dirapikan dulu menjadi huruf kecil (huruf berulang seperti `bgttt` diringkas jadi `bgt`, kata ulang angka seperti `kata2` menjadi `kata-kata`), lalu dipecah per kata: `["sy", "blm", "mkn", "dr", "pagi"]`.
2. **Petugas Kamus KBBI V (Filter Awal)**
   Setiap kata dicek ke kamus KBBI V:
   - Jika **sudah baku** (contoh: **`pagi`**) atau tanda baca, petugas langsung meloloskannya tanpa diubah.
   - Jika **singkatan / kata gaul** (contoh: **`sy`**, **`blm`**, **`mkn`**, **`dr`**), kata itu dicarikan daftar kandidat kata baku KBBI dan dinilai oleh **3 Juri**.
3. **Proses Penjurian untuk Memilih Kandidat Terbaik**
   Misalnya untuk singkatan **`"mkn"`**, kerangka konsonannya (`m-k-n`) cocok dengan beberapa kata baku sekaligus: **`makan`**, **`makin`**, dan **`makna`**. Ketiga juri memberi nilai masing-masing:
   - **Juri 1 — Juri Ejaan / Pola Huruf (Bobot 30%)**
     Ibarat menebak kata dari jejak huruf yang tersisa. Juri ini menghitung seberapa mirip huruf singkatan dengan kandidat (huruf awal sama, urutan hurufnya pas, kerangka konsonannya cocok, dan berapa huruf yang hilang).
   - **Juri 2 — Juri Kamus Media Sosial (Bobot 20%)**
     Ibarat melihat buku catatan kebiasaan netizen: apakah singkatan `"mkn"` memang lazim dipakai untuk kata `makan` atau `makin` di dataset *IndoCollex* & *Kamus Alay*.
   - **Juri 3 — Juri Konteks Dua Arah / FLAIR (Bobot Utama 50%)**
     Bayangkan dua orang membaca kalimat rumpang **`"saya belum ___ dari pagi"`**:
     - **Pembaca Maju (`id-forward`)** membaca dari **kiri ke kanan** (*"saya belum ___"*): secara bahasa, setelah kata *"belum"*, huruf demi huruf lebih wajar disambung menjadi **`makan`** daripada `makna`.
     - **Pembaca Mundur (`id-backward`)** membaca dari **kanan ke kiri** (*"___ dari pagi"*): sebelum kata *"dari pagi"*, kata **`makan`** juga lebih nyambung daripada `makin`.
4. **Keputusan Akhir**
   Nilai ketiga juri digabung. Kandidat dengan nilai tertinggi (**`makan`**) dipilih, lalu semua kata terpilih dirangkai kembali menjadi kalimat baku: **`"saya belum makan dari pagi"`**.

> **Kenapa perlu Juri FLAIR (Konteks), tidak cukup Kamus & Ejaan saja?**
> - Pada kata **`"mkn"`**, nilai ejaan `makan` (`0,8200`) dan `makin` (`0,8200`) sama persis, dan nilai kamusnya sama-sama `1,0000` (seri total!). Hanya **konteks FLAIR** yang bisa membedakan bahwa kalimat `"sy blm mkn dr pagi"` berarti **`makan`**, sedangkan `"mkn hari mkn macet"` berarti **`makin`**.
> - Pada kata **`"dr"`**, kata pendek seperti `dur` atau `dar` cuma beda 1 huruf sehingga nilai ejaannya lebih tinggi (`0,8500`) dibanding `dari` (`0,7750`). Namun karena ada dukungan konteks FLAIR + kamus, sistem tetap memilih **`dari`**.

---

## 2. Rumus Sederhana (Versi Matematika & Excel)

Seluruh rumus berikut terhubung langsung dengan 5 sheet sesuai tahapan flowchart pada [simulasi_perhitungan_flair_kbbi.xlsx](file:///home/bagas/Semester%207/nlp/docs/simulasi_perhitungan_flair_kbbi.xlsx) (format [SIMULASI.xlsx](file:///home/bagas/Semester%207/nlp/data/SIMULASI.xlsx)).

### A. Sheet 3 (`3_Hitung_Ejaan_&_Kamus`) — Skor Pola Huruf / Ejaan ($S_{\text{ejaan}}$)

Tujuannya mengukur kemiripan bentuk huruf antara token singkatan dan kandidat kata baku (nilainya `0` sampai `1`):

1. **Kemiripan Edit Levenshtein ($S_{\text{lev}}$)**:
   $$S_{\text{lev}} = \max\left(0,\; 1 - \frac{d}{L}\right)$$
   - $d$ = *edit distance* (jumlah minimum huruf yang ditambah, dihapus, atau diganti).
   - $L$ = panjang kata terpanjang antara singkatan dan kandidat.
   - Rumus Excel: `=1-(C/D)`.

2. **Tiga Pendukung Pola Huruf Lainnya**:
   - $S_{\text{subseq}}$: proporsi huruf singkatan yang muncul berurutan di kandidat (`0` s.d. `1`).
   - $S_{\text{skel}}$: kecocokan kerangka konsonan (`1,0` jika sama persis, `0,7` jika urutan konsonannya termuat, `0,0` jika tidak).
   - $S_{\text{awal}}$: bernilai `1` jika huruf pertamanya sama, `0` jika berbeda.

3. **Gabungan Skor Ejaan**:
   $$S_{\text{ejaan}} = 0{,}45 \cdot S_{\text{lev}} + 0{,}30 \cdot S_{\text{subseq}} + 0{,}15 \cdot S_{\text{skel}} + 0{,}10 \cdot S_{\text{awal}}$$
   - Rumus Excel: `=0.45*E+0.3*F+0.15*G+0.1*H`

Sementara itu, **$S_{\text{kamus}}$** bernilai antara `0,1` s.d. `1,0` berdasarkan seberapa kuat kandidat didukung oleh kamus singkatan (*IndoCollex*, *Kamus Alay*, aturan baku) dan keberadaannya di KBBI V.

---

### B. Sheet 4 (`4_Hitung_FLAIR_2_Arah`) — Skor Konteks Dua Arah FLAIR ($S_{\text{flair}}$)

Model FLAIR (`id-forward` dan `id-backward`) mengeluarkan nilai **Log-Probabilitas** (sudah dikurangi baseline kata tunggal `0,45 × unigram_log_prob` agar kata yang terlalu umum tidak selalu menang).

Karena nilai log-probabilitas bisa negatif dan sulit dibandingkan langsung dalam persen, nilainya diubah menjadi peluang `[0..1]` memakai fungsi **Softmax**:

$$P_i = \frac{e^{(x_i - x_{\max})}}{\sum_{j} e^{(x_j - x_{\max})}}$$

- **Kenapa dikurangi $x_{\max}$ dulu?** Supaya pangkat eksponensial (`EXP`) stabil dan nilai terbesar menjadi $e^0 = 1$, sehingga di Excel pasti aman dari angka terlalu besar/kecil.
- Di Excel, Softmax dibagi ke 2 langkah sederhana:
  1. `Exp Fwd` = `=EXP(C-MAX($C$sr:$C$er))` (untuk Backward pakai kolom `F`).
  2. `P_fwd` = `=D/SUM($D$sr:$D$er)` (nilai peluang agar jumlah semua kandidat satu token = `1,00`).

Lalu peluang arah maju ($P_{\text{fwd}}$) dan arah mundur ($P_{\text{bwd}}$) dirata-ratakan sama besar:

$$S_{\text{flair}} = 0{,}5 \cdot P_{\text{fwd}} + 0{,}5 \cdot P_{\text{bwd}}$$

- Rumus Excel: `=0.5*E+0.5*H`

---

### C. Sheet 5 (`5_Skor_Akhir_&_Output`) — Skor Akhir Terbobot & Penentuan Pemenang

Skor dari ketiga juri digabung sesuai parameter bobot di Sheet `1_Input_&_Preprocessing` sel `B6:B8` ($\alpha = 0{,}50$, $\beta = 0{,}30$, $\gamma = 0{,}20$):

$$\text{Skor Akhir} = \alpha \cdot S_{\text{flair}} + \beta \cdot S_{\text{ejaan}} + \gamma \cdot S_{\text{kamus}}$$

$$\text{Skor Akhir} = 0{,}50 \cdot S_{\text{flair}} + 0{,}30 \cdot S_{\text{ejaan}} + 0{,}20 \cdot S_{\text{kamus}}$$

- Rumus Excel: `='1_Input_&_Preprocessing'!$B$6*C+'1_Input_&_Preprocessing'!$B$7*D+'1_Input_&_Preprocessing'!$B$8*E`
- Kolom keputusan: `=IF(F=MAX($F$sr:$F$er),"TERPILIH","-")`

---

### D. Sheet 5 — Ambil Pemenang & Susun Kalimat Baku

Untuk setiap token singkatan, Excel otomatis mengambil kata pemenang menggunakan fungsi standar:

- Ambil kata terpilih: `=INDEX(B:B,MATCH(MAX(F:F),F:F,0))`
- Bagian bawah Sheet 5 (`HASIL AKHIR REKONSTRUKSI KALIMAT BAKU KBBI`) menggabungkan pemenang tiap token dengan kata baku yang dipertahankan dari Sheet 2 menjadi kalimat baku utuh.

---

## 3. Contoh Hitung Nyata (Token `"mkn"` pada `"sy blm mkn dr pagi"`)

Berikut angka asli pada Sheet 3–5 saat menilai `"mkn"` dengan konteks kiri **`"saya belum"`** dan konteks kanan **`"dari pagi"`**:

### Step 1: Hitung $S_{\text{ejaan}}$ untuk kandidat `"makan"`
- Singkatan `"mkn"` (3 huruf) ke `"makan"` (5 huruf): butuh sisip 2 huruf `a`, jadi $d = 2$ dan $L = 5$.
- $S_{\text{lev}} = 1 - \frac{2}{5} = 0{,}6000$
- $S_{\text{subseq}} = 1{,}0000$ (`m-k-n` berurutan di `makan`), $S_{\text{skel}} = 1{,}0000$ (`mkn` = `mkn`), $S_{\text{awal}} = 1{,}0000$ (sama-sama `m`).
- $S_{\text{ejaan}} = 0{,}45(0{,}6) + 0{,}30(1) + 0{,}15(1) + 0{,}10(1) = 0{,}27 + 0{,}30 + 0{,}15 + 0{,}10 = \mathbf{0{,}8200}$.

### Step 2: Bandingkan 3 Kandidat Teratas (`makan`, `makin`, `makna`)

| Kandidat | $S_{\text{ejaan}}$ | $S_{\text{kamus}}$ | $P_{\text{fwd}}$ | $P_{\text{bwd}}$ | $S_{\text{flair}}$ | $\text{Skor Akhir}$ | Status |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`makan`** | `0,8200` | `1,0000` | `0,2449` | `0,2338` | `0,2394` | **`0,5657`** | **TERPILIH** |
| `makin` | `0,8200` | `1,0000` | `0,1782` | `0,1835` | `0,1809` | `0,5364` | `-` |
| `makna` | `0,8200` | `0,6250` | `0,1970` | `0,1518` | `0,1744` | `0,4582` | `-` |

*(Nilai pembulatan 4 desimal; di Excel `makan` dihitung `= 0,50×0,2394 + 0,30×0,8200 + 0,20×1,0000 = 0,5657`)*.

**Kesimpulan contoh:** Dari sisi ejaan dan kamus, `makan` dan `makin` seri total (`0,8200` dan `1,0000`). **FLAIR 2 arah** yang membuat **`makan`** unggul karena jauh lebih cocok dengan kalimat `"saya belum ___ dari pagi"`.

---

## 4. Ringkasan Jawaban Cepat Saat Ditanya Dosen

1. **"Apa peran FLAIR di sini?"**
   > *"FLAIR berperan sebagai pembaca konteks berbasis karakter dari dua arah (kiri ke kanan dan kanan ke kiri). Jadi saat ada singkatan yang punya banyak arti baku seperti `mkn` (`makan`/`makin`) atau `blm`/`dr`, FLAIR memilih kata yang paling sesuai dengan kalimat di sekitarnya."*
2. **"Kenapa tidak pakai FLAIR 100%, harus digabung Ejaan dan Kamus?"**
   > *"Bobot terbesar tetap di FLAIR (50%), tapi Ejaan (30%) dan Kamus KBBI/Gaul (20%) menjaga agar kandidatnya tetap mirip secara huruf dan pasti kata baku KBBI, bukan kata asing yang kebetulan nyambung di kalimat."*
3. **"Apakah hitungan di Excel-nya statis atau hidup?"**
   > *"Rumusnya hidup di 5 sheet berurutan (`1_Input_&_Preprocessing` sampai `5_Skor_Akhir_&_Output`). Jika bobot `B6:B8` di Sheet 1 diubah, nilai Skor Akhir, pemenang `INDEX/MATCH`, sampai kalimat output di Sheet 5 ikut berubah otomatis."*
