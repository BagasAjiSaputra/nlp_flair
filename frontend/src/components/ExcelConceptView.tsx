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
              Panduan Simulasi Perhitungan Excel (Rumus Aktif .xlsx)
            </h2>
            <p className="card-subtitle">
              File Excel disusun otomatis dengan rumus live (MAX, LEN, EXP,
              SUM, IF, INDEX/MATCH) yang identik dengan mesin FLAIR + KBBI.
            </p>
          </div>
          <button
            type="button"
            className="btn btn-teal"
            onClick={handleDownloadMasterWorkbook}
            aria-disabled={downloading ? "true" : undefined}
          >
            {downloading
              ? "Menyiapkan Workbook..."
              : "Unduh Simulasi Lengkap Presentasi (.xlsx)"}
          </button>
        </div>

        <div className="stack-md">
          <div className="formula-box">
            <div>
              <strong>1. Skor Pola Huruf &amp; Ejaan (S_ejaan):</strong>{" "}
              <code>
                = 0.45 * (1 - d / L) + 0.30 * S_subseq + 0.15 * S_skel + 0.10 *
                S_awal
              </code>
            </div>
            <div>
              <strong>2. Softmax Forward &amp; Backward FLAIR:</strong>{" "}
              <code>P_fwd = EXP(L_fwd - MAX) / SUM(EXP)</code> &nbsp;|&nbsp;{" "}
              <code>P_bwd = EXP(L_bwd - MAX) / SUM(EXP)</code>
            </div>
            <div>
              <strong>3. Skor Konteks Dua Arah (S_flair):</strong>{" "}
              <code>= 0.5 * P_fwd + 0.5 * P_bwd</code>
            </div>
            <div>
              <strong>4. Skor Akhir Terbobot:</strong>{" "}
              <code>
                = alpha * S_flair + beta * S_ejaan + gamma * S_kamus
              </code>{" "}
              (default: 0.50, 0.30, 0.20 — terhubung ke sel bobot di Sheet 1)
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
                Struktur 4 Sheet pada File Simulasi Excel Presentasi
              </caption>
              <thead>
                <tr>
                  <th scope="col">Nama Sheet</th>
                  <th scope="col">Tujuan Analisis</th>
                  <th scope="col">Rumus Excel yang Digunakan</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <th scope="row" className="mono">
                    1_Ringkasan_dan_Rumus
                  </th>
                  <td data-label="Tujuan Analisis">
                    Menyimpan bobot model (0.50, 0.30, 0.20) dan ringkasan
                    kalimat input vs output baku KBBI.
                  </td>
                  <td data-label="Rumus Excel" className="mono">
                    =SUM(C6:C8)
                  </td>
                </tr>
                <tr>
                  <th scope="row" className="mono">
                    2_Preprocessing_dan_KBBI
                  </th>
                  <td data-label="Tujuan Analisis">
                    Tokenisasi, kerangka konsonan (kmrn, mkn, blm), dan deteksi
                    kata baku vs singkatan.
                  </td>
                  <td data-label="Rumus Excel" className="mono">
                    =IF(OR(...), &quot;Pertahankan&quot;, &quot;Evaluasi FLAIR&quot;)
                  </td>
                </tr>
                <tr>
                  <th scope="row" className="mono">
                    3_Simulasi_FLAIR_dan_Skor
                  </th>
                  <td data-label="Tujuan Analisis">
                    Perhitungan lengkap per kandidat KBBI: edit distance,
                    softmax id-forward &amp; id-backward, dan skor akhir.
                  </td>
                  <td data-label="Rumus Excel" className="mono">
                    =MAX(LEN(...)), =EXP(...), =SUM(...), =IF(...=MAX(...))
                  </td>
                </tr>
                <tr>
                  <th scope="row" className="mono">
                    4_Rekap_Pemenang_FLAIR
                  </th>
                  <td data-label="Tujuan Analisis">
                    Menampilkan kata baku terpilih serta membandingkan kasus
                    ambigu (&ldquo;mkn&rdquo; -&gt; makan vs makin).
                  </td>
                  <td data-label="Rumus Excel" className="mono">
                    =MAX(...), =INDEX(..., MATCH(MAX(...)))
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

