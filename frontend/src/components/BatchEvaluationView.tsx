"use client";

import React, { useId, useState } from "react";
import type { BatchEvalResponse, NormalizationResponse } from "@/types/nlp";

export function BatchEvaluationView() {
  const batchTableId = useId();
  const customInputId = useId();

  const [evalResult, setEvalResult] = useState<BatchEvalResponse | null>(null);
  const [isRunningEval, setIsRunningEval] = useState(false);

  const [customLines, setCustomLines] = useState(
    [
      "sy blm mkn dr pagi",
      "mkn hari mkn macet jln ini",
      "kmrn sy liat dia dgn tmn nya di kmpus",
      "bju br ini bgs tp harganya mhl bgt",
    ].join("\n")
  );
  const [customResults, setCustomResults] = useState<NormalizationResponse[]>(
    []
  );
  const [isRunningCustom, setIsRunningCustom] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const handleRunBenchmark = async () => {
    setIsRunningEval(true);
    setErrorMsg(null);
    try {
      const res = await fetch("/api/nlp/evaluate-batch", { method: "POST" });
      if (!res.ok) throw new Error(`Gagal memuat evaluasi (${res.status})`);
      const data: BatchEvalResponse = await res.json();
      setEvalResult(data);
    } catch (err) {
      setErrorMsg(
        err instanceof Error ? err.message : "Gagal menjalankan evaluasi batch."
      );
    } finally {
      setIsRunningEval(false);
    }
  };

  const handleRunCustomBatch = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const lines = customLines
      .split("\n")
      .map((s) => s.trim())
      .filter(Boolean);
    if (!lines.length) return;
    setIsRunningCustom(true);
    setErrorMsg(null);
    try {
      const res = await fetch("/api/nlp/normalize-batch", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ texts: lines }),
      });
      if (!res.ok) throw new Error(`Gagal memproses batch (${res.status})`);
      const data: { results: NormalizationResponse[] } = await res.json();
      setCustomResults(data.results);
    } catch (err) {
      setErrorMsg(
        err instanceof Error ? err.message : "Gagal memproses batch kustom."
      );
    } finally {
      setIsRunningCustom(false);
    }
  };

  const handleExportCustomExcel = async () => {
    const lines = customLines
      .split("\n")
      .map((s) => s.trim())
      .filter(Boolean);
    if (!lines.length) return;
    try {
      const res = await fetch("/api/nlp/export-excel-batch", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ texts: lines }),
      });
      if (!res.ok) throw new Error("Gagal mengekspor Excel batch.");
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "simulasi_batch_flair_kbbi.xlsx";
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Ekspor gagal.");
    }
  };

  return (
    <div className="stack-lg">
      {errorMsg && (
        <div role="alert" className="alert-banner">
          {errorMsg}
        </div>
      )}

      {/* Public Dataset Evaluation */}
      <section className="card" aria-labelledby="benchmark-heading">
        <div className="card-header">
          <div>
            <h2 id="benchmark-heading" className="card-title">
              Evaluasi Akurasi Dataset Uji (16 Komentar Media Sosial &amp;
              Colloquial Lexicon)
            </h2>
            <p className="card-subtitle">
              Mengukur ketepatan normalisasi FLAIR + KBBI pada kasus ambigu,
              singkatan konsonan, dan data publik.
            </p>
          </div>
          <button
            type="button"
            className="btn btn-primary"
            onClick={handleRunBenchmark}
            aria-disabled={isRunningEval ? "true" : undefined}
          >
            {isRunningEval
              ? "Menjalankan Uji Dataset..."
              : "Jalankan Evaluasi Dataset"}
          </button>
        </div>

        {evalResult && (
          <div className="stack-md">
            <div className="meta-kpi-row">
              <div className="kpi-tile">
                <div className="kpi-label">Total Sampel</div>
                <div className="kpi-value mono">
                  {evalResult.total_samples}
                </div>
              </div>
              <div className="kpi-tile">
                <div className="kpi-label">Kalimat Tepat 100%</div>
                <div className="kpi-value mono">
                  {evalResult.exact_match_count} / {evalResult.total_samples} (
                  {evalResult.exact_match_rate.toFixed(1)}%)
                </div>
              </div>
              <div className="kpi-tile">
                <div className="kpi-label">Akurasi Token Rata-rata</div>
                <div className="kpi-value mono">
                  {evalResult.avg_token_accuracy.toFixed(1)}%
                </div>
              </div>
              <div className="kpi-tile">
                <div className="kpi-label">Total Waktu CPU</div>
                <div className="kpi-value mono">
                  {evalResult.total_elapsed_ms.toFixed(0)} ms
                </div>
              </div>
            </div>

            <div
              tabIndex={0}
              role="region"
              aria-labelledby={batchTableId}
              className="table-wrapper responsive-stacked"
            >
              <table className="data-table">
                <caption id={batchTableId}>
                  Hasil Evaluasi Perbandingan Target Baku vs Prediksi FLAIR +
                  KBBI
                </caption>
                <thead>
                  <tr>
                    <th scope="col">#</th>
                    <th scope="col">Kategori</th>
                    <th scope="col">Komentar Asli</th>
                    <th scope="col">Target Baku</th>
                    <th scope="col">Prediksi Sistem</th>
                    <th scope="col">Akurasi Token</th>
                    <th scope="col">Status</th>
                  </tr>
                </thead>
                <tbody>
                  {evalResult.results.map((row) => (
                    <tr
                      key={row.id}
                      className={row.exact_match ? "is-winner" : ""}
                    >
                      <th scope="row" className="num-cell">
                        {row.id}
                      </th>
                      <td data-label="Kategori">{row.kategori}</td>
                      <td data-label="Komentar Asli" className="mono">
                        {row.komentar_asli}
                      </td>
                      <td data-label="Target Baku">{row.target_baku}</td>
                      <td data-label="Prediksi Sistem">
                        <strong>{row.predicted_baku}</strong>
                      </td>
                      <td data-label="Akurasi Token" className="num-cell">
                        {row.token_accuracy.toFixed(1)}%
                      </td>
                      <td data-label="Status">
                        {row.exact_match ? (
                          <span className="badge badge-teal">Tepat 100%</span>
                        ) : (
                          <span className="badge badge-amber">Parsial</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </section>

      {/* Custom Batch Comments */}
      <section className="card" aria-labelledby="custom-batch-heading">
        <div className="card-header">
          <div>
            <h2 id="custom-batch-heading" className="card-title">
              Uji Batch Komentar Kustom &amp; Ekspor Excel Multi-Kalimat
            </h2>
            <p className="card-subtitle">
              Masukkan beberapa komentar (satu komentar per baris) untuk
              dinormalisasi sekaligus.
            </p>
          </div>
        </div>

        <form onSubmit={handleRunCustomBatch}>
          <label htmlFor={customInputId} className="field-label">
            Daftar Komentar (1 Baris = 1 Komentar)
          </label>
          <textarea
            id={customInputId}
            className="comment-textarea"
            value={customLines}
            onChange={(e) => setCustomLines(e.target.value)}
            rows={4}
            required
          />
          <div className="toolbar-row">
            <button
              type="submit"
              className="btn btn-primary"
              aria-disabled={isRunningCustom ? "true" : undefined}
            >
              {isRunningCustom ? "Memproses..." : "Proses Semua Baris"}
            </button>
            <button
              type="button"
              className="btn btn-teal"
              onClick={handleExportCustomExcel}
            >
              Unduh Excel Batch (.xlsx)
            </button>
          </div>
        </form>

        {customResults.length > 0 && (
          <div
            className="stack-sm"
            style={{ marginBlockStart: "1.25rem" }}
            aria-live="polite"
          >
            {customResults.map((item, idx) => (
              <div key={idx} className="kpi-tile">
                <div className="kpi-label mono">Asli: {item.input_text}</div>
                <div
                  style={{
                    fontWeight: 700,
                    color: "var(--backward-teal)",
                    marginBlockStart: "0.2rem",
                  }}
                >
                  Baku: {item.normalized_text}
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}

