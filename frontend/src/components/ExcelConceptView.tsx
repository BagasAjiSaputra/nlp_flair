"use client";

import React, { useId, useState } from "react";

export function ExcelConceptView() {
  const tableId = useId();
  const [downloading, setDownloading] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const handleDownloadMasterWorkbook = async () => {
    setDownloading(true);
    setErr(null);
    try {
      const res = await fetch("/api/nlp/export-excel-presentation");
      if (!res.ok) {
        throw new Error(`Gagal mengunduh file Excel (${res.status})`);
      }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "simulasi_perhitungan_flair_kbbi.xlsx";
      a.click();
      URL.revokeObjectURL(url);
    } catch (e) {
      setErr(e instanceof Error ? e.message : "Gagal mengunduh workbook.");
    } finally {
      setDownloading(false);
    }
  };

  return (
    <div className="stack-lg">
      {err && (
        <div role="alert" className="alert-banner">
          {err}
        </div>
      )}

      <section className="card" aria-labelledby="excel-guide-heading">
        <div className="card-header">
          <div>
            <h2 id="excel-guide-heading" className="card-title">
              Simulasi Perhitungan Excel (1 Sheet Runtut Langkah demi Langkah)
            </h2>
            <p className="card-subtitle">
              Seluruh perhitungan disusun berurutan dari atas ke bawah dalam 1
              sheet (<code>Simulasi_Perhitungan</code>) agar mudah dijelaskan ke
              dosen tanpa berpindah-pindah tab.
            </p>
          </div>
          <button
            type="button"
            className="btn btn-teal"
            onClick={handleDownloadMasterWorkbook}
            aria-disabled={downloading ? "true" : undefined}
          >
            {downloading
              ? "Menyiapkan Excel..."
              : "Unduh Simulasi Excel (.xlsx)"}
          </button>
        </div>

        <div className="stack-md">
          <div className="formula-box">
            <div>
              <strong>1. Skor Pola Huruf (S_ejaan):</strong>{" "}
              <code>
                = 0.45 * S_lev + 0.30 * S_subseq + 0.15 * S_skel + 0.10 *
                S_awal
              </code>
            </div>
            <div>
              <strong>2. Peluang FLAIR 2 Arah (Softmax):</strong>{" "}
              <code>P_fwd = Exp_Fwd / SUM(Exp_Fwd)</code> &nbsp;|&nbsp;{" "}
              <code>P_bwd = Exp_Bwd / SUM(Exp_Bwd)</code>
            </div>
            <div>
              <strong>3. Gabungan Konteks FLAIR:</strong>{" "}
              <code>S_flair = 0.5 * P_fwd + 0.5 * P_bwd</code>
            </div>
            <div>
              <strong>4. Skor Akhir:</strong>{" "}
              <code>
                = 0.50 * S_flair + 0.30 * S_ejaan + 0.20 * S_kamus
              </code>
            </div>
          </div>

          <div
            tabIndex={0}
            role="region"
            aria-labelledby={tableId}
            className="table-wrapper responsive-stacked"
          >
            <table className="data-table">
              <caption id={tableId}>
                Urutan 5 Langkah pada Sheet Simulasi_Perhitungan
              </caption>
              <thead>
                <tr>
                  <th scope="col">Urutan di Excel</th>
                  <th scope="col">Apa yang Dihitung</th>
                  <th scope="col">Rumus Excel</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <th scope="row" className="mono">
                    Langkah 1
                  </th>
                  <td data-label="Apa yang Dihitung">
                    Preprocessing &amp; pemecahan kalimat komentar menjadi token
                    dan pola konsonan.
                  </td>
                  <td data-label="Rumus Excel" className="mono">
                    Tokenisasi &amp; Bobot =SUM(C6:C8)
                  </td>
                </tr>
                <tr>
                  <th scope="row" className="mono">
                    Langkah 2
                  </th>
                  <td data-label="Apa yang Dihitung">
                    Cek KBBI V untuk memisahkan kata baku (dipertahankan) dan
                    singkatan (masuk FLAIR).
                  </td>
                  <td data-label="Rumus Excel" className="mono">
                    =IF(OR(...), &quot;Pertahankan Kata&quot;, &quot;Cari
                    Kandidat...&quot;)
                  </td>
                </tr>
                <tr>
                  <th scope="row" className="mono">
                    Langkah 3
                  </th>
                  <td data-label="Apa yang Dihitung">
                    Hitung jarak edit Levenshtein, panjang maksimal, huruf awal,
                    dan skor pola huruf (S_ejaan).
                  </td>
                  <td data-label="Rumus Excel" className="mono">
                    =MAX(LEN(...)), =1-(d/L), =IF(LEFT(...))
                  </td>
                </tr>
                <tr>
                  <th scope="row" className="mono">
                    Langkah 4
                  </th>
                  <td data-label="Apa yang Dihitung">
                    Hitung peluang Softmax id-forward &amp; id-backward,
                    S_flair, Skor Akhir, dan status pemenang.
                  </td>
                  <td data-label="Rumus Excel" className="mono">
                    =EXP(...), =SUM(...), =IF(Skor=MAX(...))
                  </td>
                </tr>
                <tr>
                  <th scope="row" className="mono">
                    Langkah 5
                  </th>
                  <td data-label="Apa yang Dihitung">
                    Tarik kata baku pemenang per token dan susun kembali menjadi
                    1 kalimat baku KBBI utuh.
                  </td>
                  <td data-label="Rumus Excel" className="mono">
                    =INDEX(..., MATCH(MAX(...))) &amp; Penggabungan Teks
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </section>
    </div>
  );
}
