"use client";

import React, { useEffect, useState } from "react";
import type { EngineStatus, NormalizationResponse } from "@/types/nlp";
import { NormalizerLab } from "@/components/NormalizerLab";
import { BatchEvaluationView } from "@/components/BatchEvaluationView";
import { FlowchartView } from "@/components/FlowchartView";
import { ExcelConceptView } from "@/components/ExcelConceptView";

type SectionId = "lab" | "batch" | "flowchart" | "excel";

const NAV_ITEMS: { id: SectionId; label: string }[] = [
  { id: "lab", label: "Demo Normalisasi & FLAIR" },
  { id: "batch", label: "Evaluasi Dataset & Batch" },
  { id: "flowchart", label: "Flowchart Sistem" },
  { id: "excel", label: "Simulasi Rumus Excel" },
];

export function AppShell() {
  const [activeSection, setActiveSection] = useState<SectionId>("lab");
  const [status, setStatus] = useState<EngineStatus | null>(null);
  const [statusError, setStatusError] = useState<string | null>(null);
  const [initialSample, setInitialSample] =
    useState<NormalizationResponse | null>(null);

  useEffect(() => {
    let active = true;
    const boot = async () => {
      try {
        const res = await fetch("/api/nlp/status");
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const st: EngineStatus = await res.json();
        if (!active) return;
        setStatus(st);
        setStatusError(null);

        // Pre-run default Facebook comment for immediate visual feedback on demo open
        const normRes = await fetch("/api/nlp/normalize", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ text: "sy blm mkn dr pagi" }),
        });
        if (normRes.ok && active) {
          const data: NormalizationResponse = await normRes.json();
          setInitialSample(data);
        }
      } catch {
        if (!active) return;
        setStatusError("Backend FastAPI belum aktif di port 8000");
      }
    };
    void boot();
    return () => {
      active = false;
    };
  }, []);

  const sectionHeading: Record<
    SectionId,
    { title: string; subtitle: string }
  > = {
    lab: {
      title: "Normalisasi Kata Tidak Baku Komentar Media Sosial",
      subtitle:
        "Menggabungkan kepekaan pola huruf dua arah FLAIR (id-forward & id-backward) dengan leksikon resmi KBBI V dan IndoCollex.",
    },
    batch: {
      title: "Evaluasi Dataset Publik & Uji Batch Komentar",
      subtitle:
        "Ukur akurasi normalisasi pada komentar media sosial nyata (colloquial-indonesian-lexicon & kasus ambigu) atau proses daftar komentar sekaligus.",
    },
    flowchart: {
      title: "Flowchart Alur Kerja Algoritma FLAIR + KBBI",
      subtitle:
        "Visualisasi langkah preprocessing, deteksi KBBI, pembangkitan kandidat konsonan, dan inferensi konteks dua arah.",
    },
    excel: {
      title: "Simulasi Perhitungan Matematis di Excel",
      subtitle:
        "Unduh workbook .xlsx berisi rumus live yang menghitung persis sama dengan demo program.",
    },
  };

  return (
    <>
      <a href="#main-content" className="skip-link">
        Lewati ke konten utama
      </a>

      <header className="site-header">
        <div className="header-inner">
          <div className="brand-group">
            <div className="brand-mark" aria-hidden="true">
              NB
            </div>
            <div>
              <div className="brand-title">NusaBaku &bull; FLAIR &times; KBBI</div>
              <div className="brand-sub">
                Tugas Akhir NLP &bull; Normalisasi Komentar Media Sosial
              </div>
            </div>
          </div>

          <div className="engine-status" aria-live="polite">
            <span
              className={`status-dot ${
                statusError ? "error" : status?.ready ? "" : "loading"
              }`}
              aria-hidden="true"
            />
            {statusError ? (
              <span>{statusError}</span>
            ) : status ? (
              <span>
                {status.flair_loaded ? "FLAIR id-forward/backward" : "Mode Kamus"}{" "}
                &bull; {status.lexicon_stats.kbbi_formal_words.toLocaleString("id-ID")}{" "}
                kata KBBI ({status.device.toUpperCase()})
              </span>
            ) : (
              <span>Menghubungkan ke mesin Python FLAIR...</span>
            )}
          </div>
        </div>

        <nav className="primary-nav" aria-label="Navigasi fitur utama">
          <ul className="nav-list">
            {NAV_ITEMS.map((item) => (
              <li key={item.id}>
                <button
                  type="button"
                  className="nav-btn"
                  aria-current={activeSection === item.id ? "page" : undefined}
                  onClick={() => setActiveSection(item.id)}
                >
                  {item.label}
                </button>
              </li>
            ))}
          </ul>
        </nav>
      </header>

      <main id="main-content" className="main-shell" tabIndex={-1}>
        <div className="page-intro">
          <div>
            <h1>{sectionHeading[activeSection].title}</h1>
            <p>{sectionHeading[activeSection].subtitle}</p>
          </div>
        </div>

        {activeSection === "lab" && (
          <NormalizerLab
            key={initialSample ? initialSample.input_text : "empty"}
            initialResult={initialSample}
          />
        )}
        {activeSection === "batch" && <BatchEvaluationView />}
        {activeSection === "flowchart" && <FlowchartView />}
        {activeSection === "excel" && <ExcelConceptView />}
      </main>

      <footer className="site-footer">
        <div className="footer-inner">
          <span>
            Stack: Next.js + Python FastAPI + FLAIR (id-forward &amp;
            id-backward) + KBBI V + IndoCollex
          </span>
          <span>Inferensi CPU Ringan &bull; Siap Demo &amp; Simulasi Excel</span>
        </div>
      </footer>
    </>
  );
}

