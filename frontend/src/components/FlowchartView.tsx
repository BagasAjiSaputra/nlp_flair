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
              Flowchart Algoritma Normalisasi FLAIR + KBBI
            </h2>
            <p className="card-subtitle">
              Diagram alur kerja sistem untuk presentasi tugas akhir —
              menunjukkan proses dari input komentar hingga skor akhir Forward
              &amp; Backward FLAIR.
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
          aria-label="Diagram alur normalisasi teks FLAIR dan KBBI"
        >
          <svg
            id="flair-kbbi-flowchart-svg"
            xmlns="http://www.w3.org/2000/svg"
            viewBox="0 0 980 1160"
            style={{ width: "100%", maxWidth: "920px", height: "auto", display: "block", marginInline: "auto" }}
            role="img"
            aria-label="Flowchart Sistem Normalisasi Kata Tidak Baku Menggunakan FLAIR dan KBBI"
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

            <rect width="980" height="1160" fill="#ffffff" />

            <text
              x="490"
              y="38"
              textAnchor="middle"
              fontSize="20"
              fontWeight="800"
              fill="#0f172a"
            >
              Flowchart Normalisasi Teks Komentar Media Sosial (FLAIR + KBBI)
            </text>
            <text
              x="490"
              y="58"
              textAnchor="middle"
              fontSize="13"
              fontWeight="500"
              fill="#475569"
            >
              Deteksi Kata Tidak Baku, Pembangkitan Kandidat Konsonan KBBI, dan
              Disambiguasi Konteks Dua Arah
            </text>

            {/* Start */}
            <rect
              x="405"
              y="78"
              width="170"
              height="42"
              rx="21"
              fill="#0f172a"
            />
            <text
              x="490"
              y="104"
              textAnchor="middle"
              fontSize="14"
              fontWeight="700"
              fill="#ffffff"
            >
              Mulai
            </text>
            <path
              d="M 490 120 L 490 144"
              fill="none"
              stroke="#334155"
              strokeWidth="1.8"
              markerEnd="url(#fc-arrow)"
            />

            {/* Input */}
            <polygon
              points="315,146 695,146 665,204 285,204"
              fill="#f8fafc"
              stroke="#475569"
              strokeWidth="1.8"
            />
            <text
              x="490"
              y="171"
              textAnchor="middle"
              fontSize="14"
              fontWeight="700"
              fill="#0f172a"
            >
              Input Komentar Media Sosial
            </text>
            <text
              x="490"
              y="190"
              textAnchor="middle"
              fontSize="12"
              fontWeight="500"
              fill="#475569"
            >
              Contoh: &quot;sy blm mkn dr pagi&quot; / &quot;mkn hari mkn macet&quot;
            </text>
            <path
              d="M 490 204 L 490 230"
              fill="none"
              stroke="#334155"
              strokeWidth="1.8"
              markerEnd="url(#fc-arrow)"
            />

            {/* Preprocessing */}
            <rect
              x="255"
              y="232"
              width="470"
              height="62"
              rx="10"
              fill="#f8fafc"
              stroke="#475569"
              strokeWidth="1.8"
            />
            <text
              x="490"
              y="257"
              textAnchor="middle"
              fontSize="14"
              fontWeight="700"
              fill="#0f172a"
            >
              1. Preprocessing &amp; Tokenisasi
            </text>
            <text
              x="490"
              y="277"
              textAnchor="middle"
              fontSize="12"
              fontWeight="500"
              fill="#475569"
            >
              Normalisasi huruf berulang (bgttt -&gt; bgt), bersihkan noise,
              pecah token w1..wn
            </text>
            <path
              d="M 490 294 L 490 322"
              fill="none"
              stroke="#334155"
              strokeWidth="1.8"
              markerEnd="url(#fc-arrow)"
            />

            {/* Decision KBBI */}
            <polygon
              points="490,324 685,384 490,444 295,384"
              fill="#fffbeb"
              stroke="#b45309"
              strokeWidth="2"
            />
            <text
              x="490"
              y="378"
              textAnchor="middle"
              fontSize="14"
              fontWeight="700"
              fill="#0f172a"
            >
              Cek KBBI V &amp; Morfologi:
            </text>
            <text
              x="490"
              y="397"
              textAnchor="middle"
              fontSize="12"
              fontWeight="500"
              fill="#475569"
            >
              Apakah token wi Kata Baku?
            </text>

            {/* Yes branch */}
            <path
              d="M 295 384 L 145 384 L 145 462"
              fill="none"
              stroke="#334155"
              strokeWidth="1.8"
              markerEnd="url(#fc-arrow)"
            />
            <rect x="192" y="364" width="48" height="20" rx="4" fill="#ffffff" />
            <text
              x="216"
              y="378"
              textAnchor="middle"
              fontSize="12"
              fontWeight="700"
              fill="#0f172a"
            >
              Ya
            </text>
            <rect
              x="35"
              y="464"
              width="220"
              height="64"
              rx="10"
              fill="#f0fdfa"
              stroke="#0f766e"
              strokeWidth="1.8"
            />
            <text
              x="145"
              y="490"
              textAnchor="middle"
              fontSize="14"
              fontWeight="700"
              fill="#0f172a"
            >
              Pertahankan Token wi
            </text>
            <text
              x="145"
              y="510"
              textAnchor="middle"
              fontSize="12"
              fontWeight="500"
              fill="#475569"
            >
              Status: Kata Baku KBBI
            </text>

            {/* No branch */}
            <path
              d="M 490 444 L 490 478"
              fill="none"
              stroke="#334155"
              strokeWidth="1.8"
              markerEnd="url(#fc-arrow)"
            />
            <rect x="498" y="449" width="122" height="20" rx="4" fill="#ffffff" />
            <text
              x="559"
              y="463"
              textAnchor="middle"
              fontSize="12"
              fontWeight="700"
              fill="#0f172a"
            >
              Tidak (OOV/Slang)
            </text>

            {/* Candidate gen */}
            <rect
              x="305"
              y="480"
              width="520"
              height="72"
              rx="10"
              fill="#f8fafc"
              stroke="#475569"
              strokeWidth="1.8"
            />
            <text
              x="565"
              y="504"
              textAnchor="middle"
              fontSize="14"
              fontWeight="700"
              fill="#0f172a"
            >
              2. Pembangkitan Kandidat Kata Baku KBBI (c1 .. ck)
            </text>
            <text
              x="565"
              y="523"
              textAnchor="middle"
              fontSize="12"
              fontWeight="500"
              fill="#475569"
            >
              Pola Konsonan (k-m-r-n -&gt; kemarin) + Levenshtein + KBBI Redirect
              + IndoCollex
            </text>
            <text
              x="565"
              y="540"
              textAnchor="middle"
              fontSize="11.5"
              fontWeight="600"
              fill="#1e293b"
            >
              Hitung S_ejaan &amp; S_kamus tiap kandidat
            </text>

            {/* Split Forward & Backward */}
            <path
              d="M 565 552 L 565 574 M 380 574 L 750 574"
              fill="none"
              stroke="#334155"
              strokeWidth="1.8"
            />
            <path
              d="M 380 574 L 380 598"
              fill="none"
              stroke="#334155"
              strokeWidth="1.8"
              markerEnd="url(#fc-arrow)"
            />
            <path
              d="M 750 574 L 750 598"
              fill="none"
              stroke="#334155"
              strokeWidth="1.8"
              markerEnd="url(#fc-arrow)"
            />

            <rect
              x="235"
              y="600"
              width="290"
              height="84"
              rx="10"
              fill="#eff6ff"
              stroke="#1d4ed8"
              strokeWidth="2"
            />
            <text
              x="380"
              y="625"
              textAnchor="middle"
              fontSize="14"
              fontWeight="700"
              fill="#1d4ed8"
            >
              3a. FLAIR Forward (id-forward)
            </text>
            <text
              x="380"
              y="645"
              textAnchor="middle"
              fontSize="12"
              fontWeight="500"
              fill="#475569"
            >
              Baca karakter kiri -&gt; kanan (konteks awal)
            </text>
            <text
              x="380"
              y="665"
              textAnchor="middle"
              fontSize="11.5"
              fontWeight="600"
              fill="#1e293b"
            >
              Log-Prob Forward -&gt; Softmax P_fwd(cj)
            </text>

            <rect
              x="605"
              y="600"
              width="290"
              height="84"
              rx="10"
              fill="#f0fdfa"
              stroke="#0f766e"
              strokeWidth="2"
            />
            <text
              x="750"
              y="625"
              textAnchor="middle"
              fontSize="14"
              fontWeight="700"
              fill="#0f766e"
            >
              3b. FLAIR Backward (id-backward)
            </text>
            <text
              x="750"
              y="645"
              textAnchor="middle"
              fontSize="12"
              fontWeight="500"
              fill="#475569"
            >
              Baca karakter kanan -&gt; kiri (konteks akhir)
            </text>
            <text
              x="750"
              y="665"
              textAnchor="middle"
              fontSize="11.5"
              fontWeight="600"
              fill="#1e293b"
            >
              Log-Prob Backward -&gt; Softmax P_bwd(cj)
            </text>

            {/* Merge */}
            <path
              d="M 380 684 L 380 710 L 750 710 L 750 684"
              fill="none"
              stroke="#334155"
              strokeWidth="1.8"
            />
            <path
              d="M 565 710 L 565 734"
              fill="none"
              stroke="#334155"
              strokeWidth="1.8"
              markerEnd="url(#fc-arrow)"
            />

            {/* Scoring */}
            <rect
              x="305"
              y="736"
              width="520"
              height="78"
              rx="10"
              fill="#f8fafc"
              stroke="#475569"
              strokeWidth="1.8"
            />
            <text
              x="565"
              y="760"
              textAnchor="middle"
              fontSize="14"
              fontWeight="700"
              fill="#0f172a"
            >
              4. Perhitungan Skor Gabungan &amp; Seleksi Terbaik
            </text>
            <text
              x="565"
              y="780"
              textAnchor="middle"
              fontSize="11.5"
              fontWeight="600"
              fill="#1e293b"
            >
              S_flair = 0.5 * P_fwd + 0.5 * P_bwd
            </text>
            <text
              x="565"
              y="799"
              textAnchor="middle"
              fontSize="11.5"
              fontWeight="600"
              fill="#1e293b"
            >
              Skor Akhir = 0.50*S_flair + 0.30*S_ejaan + 0.20*S_kamus -&gt; argmax
            </text>

            {/* Merge to loop */}
            <path
              d="M 145 528 L 145 863 L 348 863"
              fill="none"
              stroke="#334155"
              strokeWidth="1.8"
              markerEnd="url(#fc-arrow)"
            />
            <path
              d="M 565 814 L 565 826 L 490 826 L 490 834"
              fill="none"
              stroke="#334155"
              strokeWidth="1.8"
              markerEnd="url(#fc-arrow)"
            />

            <rect
              x="350"
              y="836"
              width="280"
              height="54"
              rx="27"
              fill="#fffbeb"
              stroke="#b45309"
              strokeWidth="2"
            />
            <text
              x="490"
              y="868"
              textAnchor="middle"
              fontSize="14"
              fontWeight="700"
              fill="#0f172a"
            >
              Masih ada token berikutnya?
            </text>

            <path
              d="M 630 863 L 936 863 L 936 310 L 492 310"
              fill="none"
              stroke="#334155"
              strokeWidth="1.8"
              markerEnd="url(#fc-arrow)"
            />
            <rect x="770" y="844" width="38" height="20" rx="4" fill="#ffffff" />
            <text
              x="789"
              y="858"
              textAnchor="middle"
              fontSize="12"
              fontWeight="700"
              fill="#0f172a"
            >
              Ya
            </text>

            <path
              d="M 490 890 L 490 924"
              fill="none"
              stroke="#334155"
              strokeWidth="1.8"
              markerEnd="url(#fc-arrow)"
            />
            <rect x="498" y="895" width="46" height="20" rx="4" fill="#ffffff" />
            <text
              x="521"
              y="909"
              textAnchor="middle"
              fontSize="12"
              fontWeight="700"
              fill="#0f172a"
            >
              Tidak
            </text>

            {/* Postprocessing */}
            <rect
              x="255"
              y="926"
              width="470"
              height="58"
              rx="10"
              fill="#f8fafc"
              stroke="#475569"
              strokeWidth="1.8"
            />
            <text
              x="490"
              y="951"
              textAnchor="middle"
              fontSize="14"
              fontWeight="700"
              fill="#0f172a"
            >
              5. Rekonstruksi Kalimat Baku &amp; Klitika (-nya / -ku / -mu)
            </text>
            <text
              x="490"
              y="971"
              textAnchor="middle"
              fontSize="12"
              fontWeight="500"
              fill="#475569"
            >
              Gabungkan spasi klitika (tmn nya -&gt; temannya), susun kalimat formal
            </text>
            <path
              d="M 490 984 L 490 1010"
              fill="none"
              stroke="#334155"
              strokeWidth="1.8"
              markerEnd="url(#fc-arrow)"
            />

            {/* Output */}
            <polygon
              points="275,1012 735,1012 705,1072 245,1072"
              fill="#f0fdfa"
              stroke="#0f766e"
              strokeWidth="1.8"
            />
            <text
              x="490"
              y="1038"
              textAnchor="middle"
              fontSize="14"
              fontWeight="700"
              fill="#0f172a"
            >
              Output: Kalimat Baku KBBI, Skor FLAIR &amp; Ekspor Excel (.xlsx)
            </text>
            <text
              x="490"
              y="1057"
              textAnchor="middle"
              fontSize="12"
              fontWeight="500"
              fill="#475569"
            >
              Tampil di Antarmuka Next.js + File Simulasi Rumus Excel
            </text>
            <path
              d="M 490 1072 L 490 1098"
              fill="none"
              stroke="#334155"
              strokeWidth="1.8"
              markerEnd="url(#fc-arrow)"
            />

            {/* End */}
            <rect
              x="405"
              y="1100"
              width="170"
              height="42"
              rx="21"
              fill="#0f172a"
            />
            <text
              x="490"
              y="1126"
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

