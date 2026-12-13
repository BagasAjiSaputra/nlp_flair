"use client";

import React, { useId, useState } from "react";
import type { NormalizationResponse, TokenAnalysis } from "@/types/nlp";

const PRESET_COMMENTS: { label: string; text: string }[] = [
  { label: "mkn -> makan", text: "sy blm mkn dr pagi" },
  { label: "mkn -> makin (Ambigu)", text: "mkn hari mkn macet jln ini" },
  { label: "kmrn & tmn nya", text: "kmrn sy liat dia dgn tmn nya di kmpus" },
  { label: "Komentar Produk", text: "bju br ini bgs tp harganya mhl bgt" },
  { label: "Sapaan Facebook", text: "gpp yg penting km sehat trs ya" },
  { label: "KBBI Tidak Baku", text: "analisa resiko apotik ini aktip sekali" },
];

interface NormalizerLabProps {
  initialResult: NormalizationResponse | null;
}

export function NormalizerLab({ initialResult }: NormalizerLabProps) {
  const inputId = useId();
  const hintId = useId();
  const tableTitleId = useId();

  const [comment, setComment] = useState(
    initialResult?.input_text ?? "sy blm mkn dr pagi"
  );
  const [result, setResult] = useState<NormalizationResponse | null>(
    initialResult
  );
  const [selectedTokenIdx, setSelectedTokenIdx] = useState<number | null>(() => {
    if (!initialResult) return null;
    const firstChanged = initialResult.tokens.find((t) => t.candidates.length > 0);
    return firstChanged ? firstChanged.index : null;
  });
  const [isLoading, setIsLoading] = useState(false);
  const [isExporting, setIsExporting] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [statusNote, setStatusNote] = useState<string>("");

  const runNormalization = async (textToAnalyze: string) => {
    const trimmed = textToAnalyze.trim();
    if (!trimmed) {
      setErrorMsg("Masukkan komentar media sosial terlebih dahulu sebelum menormalisasi.");
      return;
    }

    setIsLoading(true);
    setErrorMsg(null);
    setStatusNote("Memproses tokenisasi dan evaluasi konteks dua arah FLAIR...");

    try {
      const res = await fetch("/api/nlp/normalize", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: trimmed }),
      });
      if (!res.ok) {
        const errBody = await res.json().catch(() => ({}));
        throw new Error(
          errBody.detail || `Server mengembalikan status ${res.status}`
        );
      }
      const data: NormalizationResponse = await res.json();
      setResult(data);
      const firstWithCands = data.tokens.find((t) => t.candidates.length > 0);
      setSelectedTokenIdx(firstWithCands ? firstWithCands.index : null);
      setStatusNote(
        `Selesai dalam ${data.elapsed_ms.toFixed(0)} ms. ${data.stats.normalized_count} token dinormalisasi ke KBBI.`
      );
    } catch (err) {
      setErrorMsg(
        err instanceof Error
          ? err.message
          : "Gagal menghubungi backend Python FLAIR. Pastikan server FastAPI berjalan di port 8000."
      );
      setStatusNote("");
    } finally {
      setIsLoading(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    await runNormalization(comment);
  };

  const handlePresetClick = async (presetText: string) => {
    setComment(presetText);
    await runNormalization(presetText);
  };

  const handleExportExcel = async () => {
    const targetText = (result?.input_text || comment).trim();
    if (!targetText) return;
    setIsExporting(true);
    setErrorMsg(null);
    try {
      const res = await fetch("/api/nlp/export-excel", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: targetText }),
      });
      if (!res.ok) {
        throw new Error("Gagal membuat file simulasi Excel (.xlsx).");
      }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "simulasi_perhitungan_flair_kbbi.xlsx";
      a.click();
      URL.revokeObjectURL(url);
      setStatusNote("File simulasi Excel (.xlsx) berisi rumus aktif berhasil diunduh.");
    } catch (err) {
      setErrorMsg(
        err instanceof Error ? err.message : "Gagal mengekspor file Excel."
      );
    } finally {
      setIsExporting(false);
    }
  };

  const activeToken: TokenAnalysis | undefined = result?.tokens.find(
    (t) => t.index === selectedTokenIdx
  );
  const winningCandidate = activeToken?.candidates.find((c) => c.is_winner);

  return (
    <div className="stack-lg">
      {/* Live status announcement for assistive tech */}
      <div role="status" aria-live="polite" className="visually-hidden">
        {statusNote}
      </div>

      {errorMsg && (
        <div role="alert" className="alert-banner">
          {errorMsg}
        </div>
      )}

      {/* Input & Output Panels */}
      <div className="grid-2">
        <section className="card" aria-labelledby="input-heading">
          <div className="card-header">
            <div>
              <h2 id="input-heading" className="card-title">
                Input Komentar Media Sosial
              </h2>
              <p className="card-subtitle">
                Ketik komentar Facebook atau pilih contoh kasus uji di bawah.
              </p>
            </div>
          </div>

          <form onSubmit={handleSubmit}>
            <label htmlFor={inputId} className="field-label">
              Teks Komentar Tidak Baku
            </label>
            <p id={hintId} className="field-hint">
              Mendukung singkatan konsonan (kmrn, mkn, blm, dgn), bahasa gaul
              (gak, gpp, otw, bgt), dan ejaan tidak baku KBBI.
            </p>
            <textarea
              id={inputId}
              name="comment"
              className="comment-textarea"
              value={comment}
              onChange={(e) => setComment(e.target.value)}
              onKeyDown={(e) => {
                if (
                  (e.ctrlKey || e.metaKey) &&
                  e.key === "Enter" &&
                  !e.nativeEvent.isComposing
                ) {
                  e.preventDefault();
                  void runNormalization(comment);
                }
              }}
              aria-describedby={hintId}
              required
            />

            <div className="toolbar-row">
              <button
                type="submit"
                className="btn btn-primary"
                aria-disabled={isLoading ? "true" : undefined}
              >
                {isLoading ? "Menganalisis FLAIR..." : "Normalisasi Kalimat"}
              </button>
              <button
                type="button"
                className="btn btn-teal"
                onClick={handleExportExcel}
                aria-disabled={isExporting ? "true" : undefined}
              >
                {isExporting
                  ? "Menyusun Excel..."
                  : "Unduh Simulasi Excel (.xlsx)"}
              </button>
            </div>
          </form>

          <div className="preset-strip" aria-label="Contoh komentar cepat">
            {PRESET_COMMENTS.map((preset) => (
              <button
                key={preset.text}
                type="button"
                className="preset-chip"
                onClick={() => void handlePresetClick(preset.text)}
              >
                {preset.label}: &ldquo;{preset.text}&rdquo;
              </button>
            ))}
          </div>
        </section>

        <section className="card" aria-labelledby="output-heading">
          <div className="card-header">
            <div>
              <h2 id="output-heading" className="card-title">
                Hasil Normalisasi Baku (KBBI)
              </h2>
              <p className="card-subtitle">
                Rekonstruksi kalimat formal beserta statistik token.
              </p>
            </div>
            {result && (
              <span className="badge badge-teal">
                FLAIR: {result.flair_mode}
              </span>
            )}
          </div>

          {result ? (
            <div className="stack-md">
              <div className="output-box" aria-live="polite">
                {result.normalized_text}
              </div>

              <div className="meta-kpi-row">
                <div className="kpi-tile">
                  <div className="kpi-label">Total Token</div>
                  <div className="kpi-value mono">
                    {result.stats.total_tokens}
                  </div>
                </div>
                <div className="kpi-tile">
                  <div className="kpi-label">Sudah Baku KBBI</div>
                  <div className="kpi-value mono">
                    {result.stats.baku_count}
                  </div>
                </div>
                <div className="kpi-tile">
                  <div className="kpi-label">Dinormalisasi</div>
                  <div className="kpi-value mono">
                    {result.stats.normalized_count}
                  </div>
                </div>
                <div className="kpi-tile">
                  <div className="kpi-label">Waktu Inferensi CPU</div>
                  <div className="kpi-value mono">
                    {result.elapsed_ms.toFixed(0)} ms
                  </div>
                </div>
              </div>

              <div>
                <h3 className="field-label">
                  Peta Token (Klik token kuning untuk membedah skor FLAIR)
                </h3>
                <div className="token-strip">
                  {result.tokens.map((tok) => {
                    const hasInspection = tok.candidates.length > 0;
                    const isSelected = selectedTokenIdx === tok.index;
                    return (
                      <button
                        key={`${tok.index}-${tok.original}`}
                        type="button"
                        className={`token-pill ${
                          tok.changed ? "is-normalized" : "is-baku"
                        }`}
                        aria-pressed={isSelected}
                        onClick={() => {
                          if (hasInspection) setSelectedTokenIdx(tok.index);
                        }}
                        disabled={!hasInspection}
                      >
                        <span className="token-orig">{tok.original}</span>
                        <span className="token-norm">{tok.normalized}</span>
                      </button>
                    );
                  })}
                </div>
              </div>
            </div>
          ) : (
            <p className="card-subtitle">
              Belum ada hasil. Tekan &ldquo;Normalisasi Kalimat&rdquo; untuk
              memulai.
            </p>
          )}
        </section>
      </div>

      {/* Signature Element: Bidirectional FLAIR Character Inspector */}
      {result && activeToken && activeToken.candidates.length > 0 && (
        <section className="card" aria-labelledby="inspector-heading">
          <div className="card-header">
            <div>
              <h2 id="inspector-heading" className="card-title">
                Inspektor Konteks Dua Arah FLAIR: Token &ldquo;
                <span className="mono">{activeToken.original}</span>&rdquo;
                &rarr; &ldquo;
                <span className="mono">{activeToken.normalized}</span>&rdquo;
              </h2>
              <p className="card-subtitle">
                {activeToken.reason} &bull; Kerangka konsonan:{" "}
                <code className="mono">{activeToken.consonant_skeleton}</code>
              </p>
            </div>
            <span className="badge badge-amber">{activeToken.status}</span>
          </div>

          {/* Bidirectional Context Ribbon */}
          <div className="flair-ribbon">
            <div className="context-lane forward">
              <span className="lane-tag">
                FLAIR Forward (id-forward) &rarr;
              </span>
              <span className="lane-text">
                {activeToken.left_context
                  ? `"${activeToken.left_context} [?]"`
                  : '"<awal kalimat> [?]"'}
              </span>
              <span className="card-subtitle">
                Membaca karakter kiri ke kanan sebelum token target
              </span>
            </div>

            <div className="target-node">
              <span className="lane-tag" style={{ color: "var(--slang-amber)" }}>
                Token Target
              </span>
              <span className="mono">{activeToken.preprocessed}</span>
              <span className="card-subtitle">
                konsonan: {activeToken.consonant_skeleton}
              </span>
            </div>

            <div className="context-lane backward">
              <span className="lane-tag">
                &larr; FLAIR Backward (id-backward)
              </span>
              <span className="lane-text">
                {activeToken.right_context
                  ? `"[?] ${activeToken.right_context}"`
                  : '"[?] <akhir kalimat>"'}
              </span>
              <span className="card-subtitle">
                Membaca karakter kanan ke kiri sesudah token target
              </span>
            </div>
          </div>

          {/* Candidate Scoring Table */}
          <div
            tabIndex={0}
            role="region"
            aria-labelledby={tableTitleId}
            className="table-wrapper responsive-stacked"
          >
            <table className="data-table">
              <caption id={tableTitleId}>
                Perbandingan Skor Kandidat KBBI (Rumus Identik dengan Simulasi
                Excel Sheet 3-5)
              </caption>
              <thead>
                <tr>
                  <th scope="col">Kandidat KBBI</th>
                  <th scope="col">Sumber</th>
                  <th scope="col">Edit Dist.</th>
                  <th scope="col">S_ejaan</th>
                  <th scope="col">Log-Prob Fwd</th>
                  <th scope="col">P_fwd</th>
                  <th scope="col">Log-Prob Bwd</th>
                  <th scope="col">P_bwd</th>
                  <th scope="col">S_flair</th>
                  <th scope="col">S_kamus</th>
                  <th scope="col">Skor Akhir</th>
                  <th scope="col">Status</th>
                </tr>
              </thead>
              <tbody>
                {activeToken.candidates.map((c) => (
                  <tr key={c.word} className={c.is_winner ? "is-winner" : ""}>
                    <th scope="row" className="mono">
                      {c.word}
                    </th>
                    <td data-label="Sumber">{c.source}</td>
                    <td data-label="Edit Dist." className="num-cell">
                      {c.edit_distance}
                    </td>
                    <td data-label="S_ejaan" className="num-cell">
                      {c.spelling_score.toFixed(4)}
                    </td>
                    <td data-label="Log-Prob Fwd" className="num-cell">
                      {c.forward_log_prob.toFixed(4)}
                    </td>
                    <td data-label="P_fwd" className="num-cell">
                      {c.forward_prob.toFixed(4)}
                    </td>
                    <td data-label="Log-Prob Bwd" className="num-cell">
                      {c.backward_log_prob.toFixed(4)}
                    </td>
                    <td data-label="P_bwd" className="num-cell">
                      {c.backward_prob.toFixed(4)}
                    </td>
                    <td data-label="S_flair" className="num-cell">
                      {c.flair_score.toFixed(4)}
                    </td>
                    <td data-label="S_kamus" className="num-cell">
                      {c.lexicon_prior.toFixed(4)}
                    </td>
                    <td data-label="Skor Akhir" className="num-cell">
                      <strong>{c.final_score.toFixed(4)}</strong>
                    </td>
                    <td data-label="Status">
                      {c.is_winner ? (
                        <span className="badge badge-teal">
                          Terpilih ({c.confidence_pct.toFixed(1)}%)
                        </span>
                      ) : (
                        <span className="card-subtitle">Kandidat</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {winningCandidate && (
            <div className="formula-box" style={{ marginBlockStart: "1rem" }}>
              <div>
                <strong>
                  Perhitungan Pemenang (&ldquo;{winningCandidate.word}&rdquo;):
                </strong>
              </div>
              <div>
                S_flair = 0.5 &times; {winningCandidate.forward_prob.toFixed(4)}{" "}
                + 0.5 &times; {winningCandidate.backward_prob.toFixed(4)} ={" "}
                <strong>{winningCandidate.flair_score.toFixed(4)}</strong>
              </div>
              <div>
                Skor Akhir = ({result.weights.flair.toFixed(2)} &times;{" "}
                {winningCandidate.flair_score.toFixed(4)}) + (
                {result.weights.spelling.toFixed(2)} &times;{" "}
                {winningCandidate.spelling_score.toFixed(4)}) + (
                {result.weights.lexicon.toFixed(2)} &times;{" "}
                {winningCandidate.lexicon_prior.toFixed(4)}) ={" "}
                <strong>{winningCandidate.final_score.toFixed(4)}</strong>
              </div>
            </div>
          )}
        </section>
      )}
    </div>
  );
}

