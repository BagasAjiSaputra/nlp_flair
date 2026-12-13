"use client";

import React from "react";

export function FlowchartView() {
  const handleDownloadSvg = () => {
    const svgEl = document.getElementById("flair-kbbi-flowchart-svg");
    if (!svgEl) return;
    const serializer = new XMLSerializer();
    const source =
      '<?xml version="1.0" encoding="UTF-8"?>\n' +
      serializer.serializeToString(svgEl);
    const blob = new Blob([source], { type: "image/svg+xml;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "flowchart_normalisasi_flair_kbbi.svg";
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="stack-lg">
      <div className="card">
        <div className="card-header">
          <div>
            <h2 className="card-title">
              Flowchart Alur Kerja (Versi Ringkas &amp; Mudah Dipahami)
            </h2>
            <p className="card-subtitle">
              Menunjukkan alur sederhana dari komentar media sosial &rarr; cek
              KBBI &rarr; FLAIR 2 arah &rarr; kalimat baku.
            </p>
          </div>
          <button
            type="button"
            className="btn btn-secondary"
            onClick={handleDownloadSvg}
          >
            Unduh Flowchart (.svg)
          </button>
        </div>

        <div
          className="flowchart-frame"
          tabIndex={0}
          role="region"
          aria-label="Diagram alur sederhana normalisasi teks FLAIR dan KBBI"
        >
          <svg
            id="flair-kbbi-flowchart-svg"
            xmlns="http://www.w3.org/2000/svg"
            viewBox="0 0 860 776"
            style={{
              width: "100%",
              maxWidth: "860px",
              height: "auto",
              display: "block",
              marginInline: "auto",
            }}
            role="img"
            aria-label="Flowchart Sederhana Normalisasi Kata Tidak Baku FLAIR dan KBBI"
          >
            <defs>
              <marker
                id="fc-arrow"
                viewBox="0 0 10 10"
                refX="9"
                refY="5"
                markerWidth="7"
                markerHeight="7"
                orient="auto-start-reverse"
              >
                <path d="M 0 1 L 10 5 L 0 9 z" fill="#334155" />
              </marker>
            </defs>

            <rect width="860" height="776" fill="#ffffff" />

            <text
              x="430"
              y="34"
              textAnchor="middle"
              fontSize="20"
              fontWeight="800"
              fill="#0f172a"
            >
              Flowchart Normalisasi Komentar Media Sosial (FLAIR + KBBI)
            </text>
            <text
              x="430"
              y="54"
              textAnchor="middle"
              fontSize="13"
              fontWeight="500"
              fill="#475569"
            >
              Alur ringkas perubahan kata tidak baku menjadi kata baku sesuai
              KBBI
            </text>

            {/* Mulai */}
            <rect x="355" y="70" width="150" height="38" rx="19" fill="#0f172a" />
            <text
              x="430"
              y="94"
              textAnchor="middle"
              fontSize="14"
              fontWeight="700"
              fill="#ffffff"
            >
              Mulai
            </text>
            <path
              d="M 430 108 L 430 130"
              fill="none"
              stroke="#334155"
              strokeWidth="1.8"
              markerEnd="url(#fc-arrow)"
            />

            {/* Input */}
            <polygon
              points="245,132 635,132 610,184 220,184"
              fill="#f8fafc"
              stroke="#475569"
              strokeWidth="1.8"
            />
            <text
              x="430"
              y="155"
              textAnchor="middle"
              fontSize="15"
              fontWeight="700"
              fill="#0f172a"
            >
              Input Komentar Media Sosial
            </text>
            <text
              x="430"
              y="174"
              textAnchor="middle"
              fontSize="12.5"
              fontWeight="500"
              fill="#475569"
            >
              Contoh: &quot;sy blm mkn&quot;
            </text>
            <path
              d="M 430 184 L 430 206"
              fill="none"
              stroke="#334155"
              strokeWidth="1.8"
              markerEnd="url(#fc-arrow)"
            />

            {/* 1. Preprocessing */}
            <rect
              x="200"
              y="208"
              width="460"
              height="54"
              rx="10"
              fill="#f8fafc"
              stroke="#475569"
              strokeWidth="1.8"
            />
            <text
              x="430"
              y="232"
              textAnchor="middle"
              fontSize="15"
              fontWeight="700"
              fill="#0f172a"
            >
              1. Rapikan Teks &amp; Pecah Per Kata
            </text>
            <text
              x="430"
              y="250"
              textAnchor="middle"
              fontSize="12.5"
              fontWeight="500"
              fill="#475569"
            >
              Hapus huruf berulang (bgttt -&gt; bgt), pisahkan setiap kata
            </text>
            <path
              d="M 430 262 L 430 286"
              fill="none"
              stroke="#334155"
              strokeWidth="1.8"
              markerEnd="url(#fc-arrow)"
            />

            {/* Keputusan KBBI */}
            <polygon
              points="430,288 605,338 430,388 255,338"
              fill="#fffbeb"
              stroke="#b45309"
              strokeWidth="2"
            />
            <text
              x="430"
              y="334"
              textAnchor="middle"
              fontSize="15"
              fontWeight="700"
              fill="#0f172a"
            >
              Cek Kamus KBBI:
            </text>
            <text
              x="430"
              y="353"
              textAnchor="middle"
              fontSize="12.5"
              fontWeight="500"
              fill="#475569"
            >
              Kata sudah baku?
            </text>

            {/* Cabang Ya (Kiri) */}
            <path
              d="M 255 338 L 130 338 L 130 412"
              fill="none"
              stroke="#334155"
              strokeWidth="1.8"
              markerEnd="url(#fc-arrow)"
            />
            <rect x="165" y="319" width="60" height="18" rx="4" fill="#ffffff" />
            <text
              x="195"
              y="332"
              textAnchor="middle"
              fontSize="12.5"
              fontWeight="700"
              fill="#0f172a"
            >
              Ya
            </text>

            <rect
              x="30"
              y="414"
              width="200"
              height="62"
              rx="10"
              fill="#f0fdfa"
              stroke="#0f766e"
              strokeWidth="1.8"
            />
            <text
              x="130"
              y="442"
              textAnchor="middle"
              fontSize="15"
              fontWeight="700"
              fill="#0f172a"
            >
              Pertahankan Kata
            </text>
            <text
              x="130"
              y="461"
              textAnchor="middle"
              fontSize="12.5"
              fontWeight="500"
              fill="#475569"
            >
              Kata sudah sesuai KBBI
            </text>

            {/* Cabang Tidak (Kanan) */}
            <path
              d="M 605 338 L 680 338 L 680 388"
              fill="none"
              stroke="#334155"
              strokeWidth="1.8"
              markerEnd="url(#fc-arrow)"
            />
            <rect x="615" y="318" width="124" height="18" rx="4" fill="#ffffff" />
            <text
              x="677"
              y="331"
              textAnchor="middle"
              fontSize="12.5"
              fontWeight="700"
              fill="#0f172a"
            >
              Tidak (Singkatan)
            </text>

            {/* 2. Cari Kandidat */}
            <rect
              x="370"
              y="390"
              width="460"
              height="56"
              rx="10"
              fill="#f8fafc"
              stroke="#475569"
              strokeWidth="1.8"
            />
            <text
              x="600"
              y="414"
              textAnchor="middle"
              fontSize="15"
              fontWeight="700"
              fill="#0f172a"
            >
              2. Cari Kandidat Kata Baku KBBI
            </text>
            <text
              x="600"
              y="433"
              textAnchor="middle"
              fontSize="12.5"
              fontWeight="500"
              fill="#475569"
            >
              Cocokkan pola huruf &amp; kamus (&quot;mkn&quot; -&gt; makan,
              makin, makna)
            </text>

            {/* Split Forward & Backward */}
            <path
              d="M 600 446 L 600 462 M 482 462 L 718 462"
              fill="none"
              stroke="#334155"
              strokeWidth="1.8"
            />
            <path
              d="M 482 462 L 482 478"
              fill="none"
              stroke="#334155"
              strokeWidth="1.8"
              markerEnd="url(#fc-arrow)"
            />
            <path
              d="M 718 462 L 718 478"
              fill="none"
              stroke="#334155"
              strokeWidth="1.8"
              markerEnd="url(#fc-arrow)"
            />

            {/* 3a Forward */}
            <rect
              x="370"
              y="480"
              width="225"
              height="60"
              rx="10"
              fill="#eff6ff"
              stroke="#1d4ed8"
              strokeWidth="2"
            />
            <text
              x="482"
              y="504"
              textAnchor="middle"
              fontSize="15"
              fontWeight="700"
              fill="#1d4ed8"
            >
              3a. FLAIR Kiri -&gt; Kanan
            </text>
            <text
              x="482"
              y="524"
              textAnchor="middle"
              fontSize="12.5"
              fontWeight="500"
              fill="#475569"
            >
              Cek konteks sebelum kata
            </text>

            {/* 3b Backward */}
            <rect
              x="605"
              y="480"
              width="225"
              height="60"
              rx="10"
              fill="#f0fdfa"
              stroke="#0f766e"
              strokeWidth="2"
            />
            <text
              x="717"
              y="504"
              textAnchor="middle"
              fontSize="15"
              fontWeight="700"
              fill="#0f766e"
            >
              3b. FLAIR Kanan -&gt; Kiri
            </text>
            <text
              x="717"
              y="524"
              textAnchor="middle"
              fontSize="12.5"
              fontWeight="500"
              fill="#475569"
            >
              Cek konteks sesudah kata
            </text>

            {/* Gabung ke Pilih Terbaik */}
            <path
              d="M 482 540 L 482 556 L 718 556 L 718 540"
              fill="none"
              stroke="#334155"
              strokeWidth="1.8"
            />
            <path
              d="M 600 556 L 600 572"
              fill="none"
              stroke="#334155"
              strokeWidth="1.8"
              markerEnd="url(#fc-arrow)"
            />

            {/* 4. Pilih Terbaik */}
            <rect
              x="370"
              y="574"
              width="460"
              height="52"
              rx="10"
              fill="#f8fafc"
              stroke="#475569"
              strokeWidth="1.8"
            />
            <text
              x="600"
              y="597"
              textAnchor="middle"
              fontSize="15"
              fontWeight="700"
              fill="#0f172a"
            >
              4. Pilih Kandidat Skor Tertinggi
            </text>
            <text
              x="600"
              y="615"
              textAnchor="middle"
              fontSize="12.5"
              fontWeight="500"
              fill="#475569"
            >
              Gabungkan konteks FLAIR + kemiripan huruf -&gt; terpilih &quot;makan&quot;
            </text>

            {/* Gabung ke Output */}
            <path
              d="M 130 476 L 130 642 L 600 642 L 600 626"
              fill="none"
              stroke="#334155"
              strokeWidth="1.8"
            />
            <path
              d="M 430 642 L 430 660"
              fill="none"
              stroke="#334155"
              strokeWidth="1.8"
              markerEnd="url(#fc-arrow)"
            />

            {/* 5. Output */}
            <polygon
              points="245,662 635,662 615,712 225,712"
              fill="#f0fdfa"
              stroke="#0f766e"
              strokeWidth="1.8"
            />
            <text
              x="430"
              y="684"
              textAnchor="middle"
              fontSize="15"
              fontWeight="700"
              fill="#0f172a"
            >
              5. Susun Kalimat Baku KBBI + Excel
            </text>
            <text
              x="430"
              y="702"
              textAnchor="middle"
              fontSize="12.5"
              fontWeight="500"
              fill="#475569"
            >
              Hasil: &quot;saya belum makan&quot; &amp; unduh rumus Excel (.xlsx)
            </text>
            <path
              d="M 430 712 L 430 728"
              fill="none"
              stroke="#334155"
              strokeWidth="1.8"
              markerEnd="url(#fc-arrow)"
            />

            {/* Selesai */}
            <rect x="355" y="730" width="150" height="36" rx="18" fill="#0f172a" />
            <text
              x="430"
              y="753"
              textAnchor="middle"
              fontSize="14"
              fontWeight="700"
              fill="#ffffff"
            >
              Selesai
            </text>
          </svg>
        </div>
      </div>
    </div>
  );
}
