"""
Excel Simulation Workbook Generator (.xlsx) with Live Formulas.

Produces an academic-ready multi-sheet Excel simulation matching the exact
FLAIR Forward-Backward + KBBI mathematical scoring pipeline:
  1_Ringkasan_dan_Rumus      - Model parameters, weights, and input/output summary
  2_Preprocessing_dan_KBBI   - Tokenization, consonant skeleton, and KBBI lookup
  3_Simulasi_FLAIR_dan_Skor  - Step-by-step live Excel formulas (Levenshtein, Softmax, Final Score)
  4_Uji_Ambiguitas_Konteks   - Side-by-side context disambiguation showcase (when multiple analyses provided)
"""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
from typing import Any, Dict, List

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

HEADER_FILL = PatternFill("solid", fgColor="1E3A8A")
SUBHEADER_FILL = PatternFill("solid", fgColor="EFF6FF")
TEAL_FILL = PatternFill("solid", fgColor="CCFBF1")
AMBER_FILL = PatternFill("solid", fgColor="FEF3C7")
SECTION_FILL = PatternFill("solid", fgColor="E2E8F0")
ALT_ROW_FILL = PatternFill("solid", fgColor="F8FAFC")

THIN_SIDE = Side(style="thin", color="CBD5E1")
CELL_BORDER = Border(left=THIN_SIDE, right=THIN_SIDE, top=THIN_SIDE, bottom=THIN_SIDE)

FONT_TITLE = Font(name="Calibri", size=14, bold=True, color="0F172A")
FONT_SUBTITLE = Font(name="Calibri", size=10, italic=True, color="475569")
FONT_HEADER = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
FONT_SECTION = Font(name="Calibri", size=10, bold=True, color="0F172A")
FONT_BOLD = Font(name="Calibri", size=10, bold=True, color="0F172A")
FONT_DATA = Font(name="Calibri", size=10, color="0F172A")
FONT_FORMULA = Font(name="Calibri", size=10, color="1D4ED8")
FONT_WINNER = Font(name="Calibri", size=10, bold=True, color="0F766E")


def _style_range(ws, min_col: int, min_row: int, max_col: int, max_row: int, fill=None, font=None, align=None):
    for row in ws.iter_rows(min_row=min_row, max_row=max_row, min_col=min_col, max_col=max_col):
        for cell in row:
            cell.border = CELL_BORDER
            if fill is not None:
                cell.fill = fill
            if font is not None:
                cell.font = font
            if align is not None:
                cell.alignment = align


def _auto_fit_columns(ws, min_width: int = 11, max_width: int = 38) -> None:
    for col in ws.columns:
        col_letter = get_column_letter(col[0].column)
        longest = 0
        for cell in col:
            val = str(cell.value or "")
            if val.startswith("="):
                longest = max(longest, 12)
            else:
                longest = max(longest, len(val))
        ws.column_dimensions[col_letter].width = max(min_width, min(max_width, longest + 3))


def build_simulation_workbook(
    analyses: List[Dict[str, Any]],
    title_note: str = "Simulasi Perhitungan Normalisasi Kata Tidak Baku (FLAIR + KBBI V)",
) -> Workbook:
    """Create an openpyxl Workbook with live Excel formulas for one or more normalized comments."""
    wb = Workbook()

    # =========================================================
    # SHEET 1: 1_Ringkasan_dan_Rumus
    # =========================================================
    ws1 = wb.active
    ws1.title = "1_Ringkasan_dan_Rumus"
    ws1.views.sheetView[0].showGridLines = True

    ws1["A1"] = title_note
    ws1["A1"].font = FONT_TITLE
    ws1["A2"] = "Metode: Hybrid KBBI V + Pola Konsonan + FLAIR Bidirectional Character Language Model (id-forward & id-backward)"
    ws1["A2"].font = FONT_SUBTITLE

    ws1["A4"] = "Parameter Bobot Penilaian (Dapat Diubah Langsung — Rumus Sheet 3 Terhubung Otomatis)"
    ws1["A4"].font = FONT_SECTION

    ws1["A5"] = "Komponen"
    ws1["B5"] = "Simbol"
    ws1["C5"] = "Bobot"
    ws1["D5"] = "Keterangan Matematis"
    _style_range(ws1, 1, 5, 4, 5, fill=HEADER_FILL, font=FONT_HEADER, align=Alignment(vertical="center"))

    weights = analyses[0].get("weights", {"flair": 0.5, "spelling": 0.3, "lexicon": 0.2}) if analyses else {"flair": 0.5, "spelling": 0.3, "lexicon": 0.2}
    params = [
        ("Konteks 2 Arah FLAIR", "alpha (S_flair)", float(weights["flair"]), "0.5 * P_fwd + 0.5 * P_bwd (Softmax Log-Prob id-forward & id-backward)"),
        ("Kemiripan Ejaan & Pola Konsonan", "beta (S_ejaan)", float(weights["spelling"]), "0.45 * S_lev + 0.30 * S_subseq + 0.15 * S_skel + 0.10 * S_awal"),
        ("Prior Kamus Kolokial & KBBI", "gamma (S_kamus)", float(weights["lexicon"]), "Dukungan kamus IndoCollex, Kamus Alay, dan Redirect KBBI V"),
    ]
    for idx, (name, sym, val, desc) in enumerate(params, start=6):
        ws1[f"A{idx}"] = name
        ws1[f"B{idx}"] = sym
        ws1[f"C{idx}"] = val
        ws1[f"C{idx}"].number_format = "0.00"
        ws1[f"D{idx}"] = desc
        _style_range(ws1, 1, idx, 4, idx, fill=SUBHEADER_FILL if idx == 6 else None, font=FONT_DATA)
        ws1[f"C{idx}"].font = FONT_BOLD
        ws1[f"C{idx}"].alignment = Alignment(horizontal="right")

    ws1["A9"] = "Total Bobot"
    ws1["B9"] = "alpha + beta + gamma"
    ws1["C9"] = "=SUM(C6:C8)"
    ws1["C9"].number_format = "0.00"
    ws1["D9"] = "Harus bernilai 1.00 (100%)"
    _style_range(ws1, 1, 9, 4, 9, fill=SECTION_FILL, font=FONT_BOLD)
    ws1["C9"].alignment = Alignment(horizontal="right")

    ws1["A11"] = "Ringkasan Hasil Normalisasi Kalimat"
    ws1["A11"].font = FONT_SECTION

    headers1 = ["No", "Komentar Media Sosial (Asli)", "Pra-pemrosesan", "Hasil Normalisasi Baku (KBBI)", "Total Token", "Token Baku", "Token Dinormalisasi", "Waktu (ms)"]
    for c_idx, h in enumerate(headers1, start=1):
        ws1.cell(row=12, column=c_idx, value=h)
    _style_range(ws1, 1, 12, len(headers1), 12, fill=HEADER_FILL, font=FONT_HEADER, align=Alignment(horizontal="center", vertical="center"))

    for idx, item in enumerate(analyses, start=1):
        r = 12 + idx
        st = item["stats"]
        vals = [
            idx,
            item["input_text"],
            item["preprocessed_text"],
            item["normalized_text"],
            st["total_tokens"],
            st["baku_count"],
            st["normalized_count"],
            round(float(item["elapsed_ms"]), 2),
        ]
        for c_idx, v in enumerate(vals, start=1):
            ws1.cell(row=r, column=c_idx, value=v)
        _style_range(ws1, 1, r, len(headers1), r, fill=TEAL_FILL if idx % 2 == 1 else ALT_ROW_FILL, font=FONT_DATA)
        ws1.cell(row=r, column=4).font = FONT_WINNER

    _auto_fit_columns(ws1, min_width=12, max_width=46)
    ws1.column_dimensions["D"].width = 48

    # =========================================================
    # SHEET 2: 2_Preprocessing_dan_KBBI
    # =========================================================
    ws2 = wb.create_sheet(title="2_Preprocessing_dan_KBBI")
    ws2["A1"] = "Tahap 1 & 2: Preprocessing, Tokenisasi, Pola Konsonan, dan Pengecekan KBBI V"
    ws2["A1"].font = FONT_TITLE
    ws2["A2"] = "Token yang sudah baku di KBBI langsung dipertahankan; token singkatan / OOV masuk ke tahap FLAIR (Sheet 3)."
    ws2["A2"].font = FONT_SUBTITLE

    headers2 = [
        "Kalimat #",
        "Token #",
        "Token Asli",
        "Preprocessing",
        "Pola Konsonan",
        "Status KBBI",
        "Keputusan Pipeline (Rumus IF)",
        "Output Baku",
        "Alasan / Keterangan",
    ]
    for c_idx, h in enumerate(headers2, start=1):
        ws2.cell(row=4, column=c_idx, value=h)
    _style_range(ws2, 1, 4, len(headers2), 4, fill=HEADER_FILL, font=FONT_HEADER, align=Alignment(horizontal="center", vertical="center"))

    r2 = 5
    for s_idx, item in enumerate(analyses, start=1):
        for tok in item["tokens"]:
            status_label = {
                "baku_kbbi": "Baku KBBI",
                "non_word": "Tanda Baca / Angka",
                "singkatan_gaul": "Singkatan / Gaul",
                "oov_tidak_baku": "Tidak Baku (OOV)",
                "tidak_baku_ejaan": "Ejaan Tidak Baku KBBI",
                "ragam_cakapan": "Ragam Cakapan",
            }.get(tok["status"], tok["status"])

            row_vals = [
                s_idx,
                tok["index"] + 1,
                tok["original"],
                tok["preprocessed"],
                tok["consonant_skeleton"],
                status_label,
                f'=IF(OR(F{r2}="Baku KBBI",F{r2}="Tanda Baca / Angka"),"Pertahankan (Skip FLAIR)","Evaluasi Kandidat FLAIR")',
                tok["normalized"],
                tok["reason"],
            ]
            for c_idx, v in enumerate(row_vals, start=1):
                ws2.cell(row=r2, column=c_idx, value=v)
            fill = AMBER_FILL if tok["changed"] else (ALT_ROW_FILL if r2 % 2 == 0 else None)
            _style_range(ws2, 1, r2, len(headers2), r2, fill=fill, font=FONT_DATA)
            ws2.cell(row=r2, column=7).font = FONT_FORMULA
            if tok["changed"]:
                ws2.cell(row=r2, column=8).font = FONT_WINNER
            r2 += 1

    _auto_fit_columns(ws2, min_width=12, max_width=36)

    # =========================================================
    # SHEET 3: 3_Simulasi_FLAIR_dan_Skor
    # =========================================================
    ws3 = wb.create_sheet(title="3_Simulasi_FLAIR_dan_Skor")
    ws3["A1"] = "Tahap 3 & 4: Simulasi Perhitungan Kandidat KBBI & FLAIR Bidirectional (Rumus Excel Aktif)"
    ws3["A1"].font = FONT_TITLE
    ws3["A2"] = "Semua kolom biru dihitung otomatis oleh rumus Excel (MAX, LEN, EXP, SUM, IF) dan terhubung ke bobot di Sheet 1."
    ws3["A2"].font = FONT_SUBTITLE

    headers3 = [
        "Token Asli",
        "Kandidat KBBI",
        "Sumber",
        "Jarak Edit (d)",
        "Panjang Maks (L)",
        "S_lev = 1 - d/L",
        "S_subseq",
        "S_skel",
        "S_awal",
        "S_ejaan",
        "Log-Prob Forward (FLAIR)",
        "Exp Forward (Stabil)",
        "P_fwd (Softmax)",
        "Log-Prob Backward (FLAIR)",
        "Exp Backward (Stabil)",
        "P_bwd (Softmax)",
        "S_flair (2 Arah)",
        "S_kamus (Prior)",
        "Skor Akhir",
        "Keputusan",
    ]

    r3 = 4
    ambig_blocks: List[Dict[str, Any]] = []

    for s_idx, item in enumerate(analyses, start=1):
        norm_tokens = [t for t in item["tokens"] if t["candidates"]]
        if not norm_tokens:
            continue

        ws3.cell(row=r3, column=1, value=f'Kalimat #{s_idx}: "{item["input_text"]}" -> "{item["normalized_text"]}"')
        ws3.merge_cells(start_row=r3, start_column=1, end_row=r3, end_column=len(headers3))
        _style_range(ws3, 1, r3, len(headers3), r3, fill=SECTION_FILL, font=FONT_SECTION)
        r3 += 1

        for tok in norm_tokens:
            # Token context sub-header
            ctx_banner = (
                f'Token #{tok["index"] + 1}: "{tok["preprocessed"]}" '
                f'| Konteks Kiri (Forward ->): "{tok["left_context"] or "<awal>"}" '
                f'| Konteks Kanan (<- Backward): "{tok["right_context"] or "<akhir>"}"'
            )
            ws3.cell(row=r3, column=1, value=ctx_banner)
            ws3.merge_cells(start_row=r3, start_column=1, end_row=r3, end_column=len(headers3))
            _style_range(ws3, 1, r3, len(headers3), r3, fill=SUBHEADER_FILL, font=FONT_BOLD)
            r3 += 1

            # Column headers for this block
            for c_idx, h in enumerate(headers3, start=1):
                ws3.cell(row=r3, column=c_idx, value=h)
            _style_range(ws3, 1, r3, len(headers3), r3, fill=HEADER_FILL, font=FONT_HEADER, align=Alignment(horizontal="center", wrap_text=True))
            ws3.row_dimensions[r3].height = 28
            r3 += 1

            cands = tok["candidates"]
            start_row = r3
            end_row = r3 + len(cands) - 1

            for cand in cands:
                row_formulas = [
                    tok["preprocessed"],
                    cand["word"],
                    cand["source"],
                    cand["edit_distance"],
                    f'=MAX(LEN(A{r3}),LEN(SUBSTITUTE(B{r3}," ","")))',
                    f"=MAX(0,1-(D{r3}/E{r3}))",
                    cand["subseq_ratio"],
                    cand["skeleton_match"],
                    f"=IF(LEFT(LOWER(A{r3}),1)=LEFT(LOWER(B{r3}),1),1,0)",
                    f"=0.45*F{r3}+0.30*G{r3}+0.15*H{r3}+0.10*I{r3}",
                    cand["forward_log_prob"],
                    f"=EXP(K{r3}-MAX($K${start_row}:$K${end_row}))",
                    f"=L{r3}/SUM($L${start_row}:$L${end_row})",
                    cand["backward_log_prob"],
                    f"=EXP(N{r3}-MAX($N${start_row}:$N${end_row}))",
                    f"=O{r3}/SUM($O${start_row}:$O${end_row})",
                    f"=0.5*M{r3}+0.5*P{r3}",
                    cand["lexicon_prior"],
                    f"='1_Ringkasan_dan_Rumus'!$C$6*Q{r3}+'1_Ringkasan_dan_Rumus'!$C$7*J{r3}+'1_Ringkasan_dan_Rumus'!$C$8*R{r3}",
                    f'=IF(S{r3}=MAX($S${start_row}:$S${end_row}),"TERPILIH (BAKU)","-")',
                ]
                for c_idx, val in enumerate(row_formulas, start=1):
                    cell = ws3.cell(row=r3, column=c_idx, value=val)
                    if c_idx in (6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19):
                        cell.number_format = "0.0000"
                    elif c_idx in (4, 5):
                        cell.number_format = "0"

                row_fill = TEAL_FILL if cand["is_winner"] else None
                _style_range(ws3, 1, r3, len(headers3), r3, fill=row_fill, font=FONT_DATA)
                for f_col in (5, 6, 9, 10, 12, 13, 15, 16, 17, 19, 20):
                    ws3.cell(row=r3, column=f_col).font = FONT_WINNER if cand["is_winner"] else FONT_FORMULA
                if cand["is_winner"]:
                    ws3.cell(row=r3, column=2).font = FONT_WINNER
                r3 += 1

            ambig_blocks.append(
                {
                    "sentence_idx": s_idx,
                    "sentence": item["input_text"],
                    "token": tok["preprocessed"],
                    "winner": tok["normalized"],
                    "left": tok["left_context"],
                    "right": tok["right_context"],
                    "start_row": start_row,
                    "end_row": end_row,
                }
            )
            r3 += 1

    _auto_fit_columns(ws3, min_width=11, max_width=28)

    # =========================================================
    # SHEET 4: 4_Ringkasan_Pemenang_Tiap_Token
    # =========================================================
    ws4 = wb.create_sheet(title="4_Rekap_Pemenang_FLAIR")
    ws4["A1"] = "Rekapitulasi Pengambilan Keputusan FLAIR + KBBI Tiap Token Tidak Baku"
    ws4["A1"].font = FONT_TITLE
    ws4["A2"] = "Menunjukkan bagaimana konteks kiri (Forward) dan konteks kanan (Backward) menentukan kata baku pemenang."
    ws4["A2"].font = FONT_SUBTITLE

    headers4 = [
        "Kalimat #",
        "Kalimat Asli",
        "Token Tidak Baku",
        "Konteks Kiri (id-forward)",
        "Konteks Kanan (id-backward)",
        "Skor Akhir Tertinggi (Rumus MAX)",
        "Kata Baku Terpilih (Rumus INDEX/MATCH)",
    ]
    for c_idx, h in enumerate(headers4, start=1):
        ws4.cell(row=4, column=c_idx, value=h)
    _style_range(ws4, 1, 4, len(headers4), 4, fill=HEADER_FILL, font=FONT_HEADER, align=Alignment(horizontal="center"))

    for idx, blk in enumerate(ambig_blocks, start=5):
        sr, er = blk["start_row"], blk["end_row"]
        vals = [
            blk["sentence_idx"],
            blk["sentence"],
            blk["token"],
            blk["left"] or "<awal kalimat>",
            blk["right"] or "<akhir kalimat>",
            f"=MAX('3_Simulasi_FLAIR_dan_Skor'!S{sr}:S{er})",
            f"=INDEX('3_Simulasi_FLAIR_dan_Skor'!B{sr}:B{er},MATCH(MAX('3_Simulasi_FLAIR_dan_Skor'!S{sr}:S{er}),'3_Simulasi_FLAIR_dan_Skor'!S{sr}:S{er},0))",
        ]
        for c_idx, v in enumerate(vals, start=1):
            cell = ws4.cell(row=idx, column=c_idx, value=v)
            if c_idx == 6:
                cell.number_format = "0.0000"
        _style_range(ws4, 1, idx, len(headers4), idx, fill=ALT_ROW_FILL if idx % 2 == 0 else None, font=FONT_DATA)
        ws4.cell(row=idx, column=6).font = FONT_FORMULA
        ws4.cell(row=idx, column=7).font = FONT_WINNER

    _auto_fit_columns(ws4, min_width=14, max_width=40)
    return wb


def workbook_to_bytes(wb: Workbook) -> bytes:
    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.getvalue()


def save_workbook(wb: Workbook, out_path: str | Path) -> Path:
    p = Path(out_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    wb.save(str(p))
    return p

