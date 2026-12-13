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
              Simulasi Perhitungan Excel (5 Sheet Sesuai Tahapan Flowchart)
            </h2>
            <p className="card-subtitle">
              Format workbook dibagi ke 5 sheet berurutan (
              <code>1_Input_&amp;_Preprocessing</code> s.d.{" "}
              <code>5_Skor_Akhir_&amp;_Output</code>) dengan tabel bersih dan
              rumus Excel aktif.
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
                Struktur 5 Sheet Simulasi Perhitungan Excel
              </caption>
              <thead>
                <tr>
                  <th scope="col">Nama Sheet</th>
                  <th scope="col">Apa yang Dihitung</th>
                  <th scope="col">Rumus Excel</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <th scope="row" className="mono">
                    1_Input_&amp;_Preprocessing
                  </th>
                  <td data-label="Apa yang Dihitung">
                    Parameter bobot (B6:B8), kalimat input, hasil preprocessing,
                    tokenisasi, dan kerangka konsonan.
                  </td>
                  <td data-label="Rumus Excel" className="mono">
                    =SUM(B6:B8)
                  </td>
                </tr>
                <tr>
                  <th scope="row" className="mono">
                    2_Cek_KBBI_&amp;_Kandidat
                  </th>
                  <td data-label="Apa yang Dihitung">
                    Cek status KBBI V setiap token dan daftar kandidat kata baku
                    yang dibangkitkan.
                  </td>
                  <td data-label="Rumus Excel" className="mono">
                    Validasi &amp; Kandidat
                  </td>
                </tr>
                <tr>
                  <th scope="row" className="mono">
                    3_Hitung_Ejaan_&amp;_Kamus
                  </th>
                  <td data-label="Apa yang Dihitung">
                    Hitung kemiripan jarak edit S_lev, skor pola huruf S_ejaan,
                    dan tampilkan prior kamus S_kamus.
                  </td>
                  <td data-label="Rumus Excel" className="mono">
                    =1-(C/D), =0.45*E+0.3*F+0.15*G+0.1*H
                  </td>
                </tr>
                <tr>
                  <th scope="row" className="mono">
                    4_Hitung_FLAIR_2_Arah
                  </th>
                  <td data-label="Apa yang Dihitung">
                    Hitung Softmax LogP Forward &amp; Backward menjadi peluang
                    P_fwd, P_bwd, lalu rata-rata S_flair.
                  </td>
                  <td data-label="Rumus Excel" className="mono">
                    =EXP(...), =D/SUM(...), =0.5*E+0.5*H
                  </td>
                </tr>
                <tr>
                  <th scope="row" className="mono">
                    5_Skor_Akhir_&amp;_Output
                  </th>
                  <td data-label="Apa yang Dihitung">
                    Gabungkan S_flair + S_ejaan + S_kamus dengan bobot Sheet 1,
                    pilih argmax, dan susun kalimat baku akhir.
                  </td>
                  <td data-label="Rumus Excel" className="mono">
                    =INDEX(...,MATCH(MAX(...))), =IF(...)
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
