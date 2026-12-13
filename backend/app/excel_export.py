"""
Generator Workbook Simulasi Perhitungan Excel (.xlsx) Runtut Langkah demi Langkah.

Menghasilkan 1 sheet utama per kalimat (`Simulasi_Perhitungan`) yang mengalir lurus
dari atas ke bawah:
  - Pengaturan Bobot Rumus (terhubung ke seluruh perhitungan)
  - Langkah 1: Preprocessing & Tokenisasi
  - Langkah 2: Pengecekan Kamus KBBI V
  - Langkah 3: Skor Pola Huruf (S_ejaan) & Prior Kamus (S_kamus)
  - Langkah 4: Skor Konteks 2 Arah FLAIR (id-forward & id-backward) + Skor Akhir
  - Langkah 5: Rekap Kata Terpilih (INDEX/MATCH) & Kalimat Baku KBBI
"""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
from typing import Any, Dict, List

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

HEADER_FILL = PatternFill("solid", fgColor="1E3A8A")
STEP_FILL = PatternFill("solid", fgColor="E2E8F0")
SUBHEADER_FILL = PatternFill("solid", fgColor="EFF6FF")
TEAL_FILL = PatternFill("solid", fgColor="CCFBF1")
AMBER_FILL = PatternFill("solid", fgColor="FEF3C7")
ALT_ROW_FILL = PatternFill("solid", fgColor="F8FAFC")

THIN_SIDE = Side(style="thin", color="CBD5E1")
CELL_BORDER = Border(left=THIN_SIDE, right=THIN_SIDE, top=THIN_SIDE, bottom=THIN_SIDE)

FONT_TITLE = Font(name="Calibri", size=14, bold=True, color="0F172A")
FONT_SUBTITLE = Font(name="Calibri", size=10, italic=True, color="475569")
FONT_STEP = Font(name="Calibri", size=11, bold=True, color="0F172A")
FONT_HEADER = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
FONT_BOLD = Font(name="Calibri", size=10, bold=True, color="0F172A")
FONT_DATA = Font(name="Calibri", size=10, color="0F172A")
FONT_FORMULA = Font(name="Calibri", size=10, color="1D4ED8")
FONT_WINNER = Font(name="Calibri", size=10, bold=True, color="0F766E")

STATUS_LABELS = {
    "baku_kbbi": "Baku KBBI",
    "non_word": "Tanda Baca / Angka",
    "singkatan_gaul": "Singkatan / Gaul",
    "oov_tidak_baku": "Tidak Baku (OOV)",
    "tidak_baku_ejaan": "Ejaan Tidak Baku KBBI",
    "ragam_cakapan": "Ragam Cakapan",
}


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


def _write_step_banner(ws, row: int, text: str, max_col: int = 13) -> int:
    ws.cell(row=row, column=1, value=text)
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=max_col)
    _style_range(ws, 1, row, max_col, row, fill=STEP_FILL, font=FONT_STEP, align=Alignment(vertical="center"))
    ws.row_dimensions[row].height = 22
    return row + 1


def _populate_single_sheet(ws, analysis: Dict[str, Any]) -> None:
    ws.views.sheetView[0].showGridLines = True
    tokens = analysis["tokens"]
    weights = analysis.get("weights", {"flair": 0.50, "spelling": 0.30, "lexicon": 0.20})

    # =====================================================
    # HEADER & BOBOT RUMUS
    # =====================================================
    ws["A1"] = "SIMULASI PERHITUNGAN NORMALISASI TEKS KOMENTAR MEDIA SOSIAL (FLAIR + KBBI V)"
    ws["A1"].font = FONT_TITLE
    ws["A2"] = "Semua sel biru dihitung otomatis oleh rumus Excel secara berurutan dari Langkah 1 sampai Langkah 5."
    ws["A2"].font = FONT_SUBTITLE

    ws["A3"] = "Kalimat Input:"
    ws["A3"].font = FONT_BOLD
    ws["B3"] = analysis["input_text"]
    ws.merge_cells("B3:F3")
    _style_range(ws, 1, 3, 6, 3, fill=AMBER_FILL, font=FONT_BOLD)

    ws["G3"] = "Output Baku:"
    ws["G3"].font = FONT_BOLD
    ws.merge_cells("H3:M3")
    # Akan dihubungkan ke sel kalimat hasil pada Langkah 5 di bagian akhir fungsi

    ws["A5"] = "Komponen Bobot"
    ws["B5"] = "Simbol"
    ws["C5"] = "Nilai"
    ws["D5"] = "Rumus yang Dipakai"
    ws.merge_cells("D5:M5")
    _style_range(ws, 1, 5, 13, 5, fill=HEADER_FILL, font=FONT_HEADER)

    bobot_rows = [
        ("Bobot Konteks FLAIR", "alpha", float(weights["flair"]), "S_flair = 0.5 * P_fwd + 0.5 * P_bwd (gabungan arah maju dan mundur FLAIR)"),
        ("Bobot Pola Huruf / Ejaan", "beta", float(weights["spelling"]), "S_ejaan = 0.45*S_lev + 0.30*S_subseq + 0.15*S_skel + 0.10*S_awal"),
        ("Bobot Prior Kamus", "gamma", float(weights["lexicon"]), "S_kamus = dukungan kamus IndoCollex, Kamus Alay, dan KBBI V"),
    ]
    for offset, (nama, sym, val, ket) in enumerate(bobot_rows):
        r = 6 + offset
        ws[f"A{r}"] = nama
        ws[f"B{r}"] = sym
        ws[f"C{r}"] = val
        ws[f"C{r}"].number_format = "0.00"
        ws[f"D{r}"] = ket
        ws.merge_cells(start_row=r, start_column=4, end_row=r, end_column=13)
        _style_range(ws, 1, r, 13, r, fill=ALT_ROW_FILL, font=FONT_DATA)
        ws[f"C{r}"].font = FONT_BOLD
        ws[f"C{r}"].alignment = Alignment(horizontal="right")

    ws["A9"] = "Total Bobot"
    ws["B9"] = "alpha+beta+gamma"
    ws["C9"] = "=SUM(C6:C8)"
    ws["C9"].number_format = "0.00"
    ws["D9"] = "Harus sama dengan 1.00 (coba ubah C6..C8 untuk melihat perubahan skor otomatis)"
    ws.merge_cells("D9:M9")
    _style_range(ws, 1, 9, 13, 9, fill=SUBHEADER_FILL, font=FONT_BOLD)
    ws["C9"].font = FONT_FORMULA
    ws["C9"].alignment = Alignment(horizontal="right")

    # =====================================================
    # LANGKAH 1: PREPROCESSING & TOKENISASI
    # =====================================================
    r = _write_step_banner(ws, 11, "LANGKAH 1: Preprocessing & Pemecahan Kata (Tokenisasi)", max_col=6)
    h1 = ["No", "Token Asli", "Hasil Preprocessing", "Pola Konsonan", "Keterangan", "Jenis"]
    for c_i, h in enumerate(h1, start=1):
        ws.cell(row=r, column=c_i, value=h)
    _style_range(ws, 1, r, 6, r, fill=HEADER_FILL, font=FONT_HEADER, align=Alignment(horizontal="center"))
    r += 1

    step1_rows: Dict[int, int] = {}
    for tok in tokens:
        step1_rows[tok["index"]] = r
        vals = [
            tok["index"] + 1,
            tok["original"],
            tok["preprocessed"],
            tok["consonant_skeleton"] or "-",
            "Huruf berulang dirapikan / huruf kecil" if tok["original"] != tok["preprocessed"] else "Tetap sesuai input",
            "Kata" if tok["status"] != "non_word" else "Non-Kata",
        ]
        for c_i, v in enumerate(vals, start=1):
            ws.cell(row=r, column=c_i, value=v)
        _style_range(ws, 1, r, 6, r, fill=ALT_ROW_FILL if r % 2 == 0 else None, font=FONT_DATA)
        r += 1

    # =====================================================
    # LANGKAH 2: PENGECEKAN KAMUS KBBI V
    # =====================================================
    r += 1
    r = _write_step_banner(ws, r, "LANGKAH 2: Pengecekan Kata di Kamus KBBI V", max_col=6)
    h2 = ["No", "Token", "Status di KBBI V", "Tindakan Pipeline (Rumus IF)", "Alasan Deteksi", "Masuk FLAIR?"]
    for c_i, h in enumerate(h2, start=1):
        ws.cell(row=r, column=c_i, value=h)
    _style_range(ws, 1, r, 6, r, fill=HEADER_FILL, font=FONT_HEADER, align=Alignment(horizontal="center"))
    r += 1

    step2_rows: Dict[int, int] = {}
    for tok in tokens:
        step2_rows[tok["index"]] = r
        s1_r = step1_rows[tok["index"]]
        status_label = STATUS_LABELS.get(tok["status"], tok["status"])
        vals = [
            f"=A{s1_r}",
            f"=C{s1_r}",
            status_label,
            f'=IF(OR(C{r}="Baku KBBI",C{r}="Tanda Baca / Angka"),"Pertahankan Kata","Cari Kandidat & Hitung FLAIR")',
            tok["reason"],
            f'=IF(OR(C{r}="Baku KBBI",C{r}="Tanda Baca / Angka"),"TIDAK","YA")',
        ]
        for c_i, v in enumerate(vals, start=1):
            ws.cell(row=r, column=c_i, value=v)
        fill = AMBER_FILL if tok["changed"] else (TEAL_FILL if tok["status"] == "baku_kbbi" else None)
        _style_range(ws, 1, r, 6, r, fill=fill, font=FONT_DATA)
        ws.cell(row=r, column=4).font = FONT_FORMULA
        ws.cell(row=r, column=6).font = FONT_FORMULA
        r += 1

    # =====================================================
    # LANGKAH 3: HITUNG POLA HURUF (S_ejaan) & PRIOR KAMUS
    # =====================================================
    r += 1
    r = _write_step_banner(ws, r, "LANGKAH 3: Pembangkitan Kandidat & Skor Pola Huruf (S_ejaan) + Prior Kamus", max_col=10)
    h3 = [
        "Token Asli",
        "Kandidat KBBI",
        "Jarak Edit (d)",
        "Panjang Maks (L)",
        "S_lev = 1 - d/L",
        "Urutan Huruf (S_subseq)",
        "Pola Konsonan (S_skel)",
        "Huruf Awal (S_awal)",
        "Skor Ejaan (S_ejaan)",
        "Prior Kamus (S_kamus)",
    ]
    for c_i, h in enumerate(h3, start=1):
        ws.cell(row=r, column=c_i, value=h)
    _style_range(ws, 1, r, 10, r, fill=HEADER_FILL, font=FONT_HEADER, align=Alignment(horizontal="center", wrap_text=True))
    ws.row_dimensions[r].height = 28
    r += 1

    step3_cand_rows: Dict[tuple[int, int], int] = {}
    norm_tokens = [t for t in tokens if t["candidates"]]
    for tok in norm_tokens:
        for c_idx, cand in enumerate(tok["candidates"]):
            step3_cand_rows[(tok["index"], c_idx)] = r
            vals = [
                tok["preprocessed"],
                cand["word"],
                cand["edit_distance"],
                f'=MAX(LEN(A{r}),LEN(SUBSTITUTE(B{r}," ","")))',
                f"=MAX(0,1-(C{r}/D{r}))",
                cand["subseq_ratio"],
                cand["skeleton_match"],
                f"=IF(LEFT(LOWER(A{r}),1)=LEFT(LOWER(B{r}),1),1,0)",
                f"=0.45*E{r}+0.30*F{r}+0.15*G{r}+0.10*H{r}",
                cand["lexicon_prior"],
            ]
            for c_i, v in enumerate(vals, start=1):
                cell = ws.cell(row=r, column=c_i, value=v)
                if c_i in (5, 6, 7, 8, 9, 10):
                    cell.number_format = "0.0000"
                elif c_i in (3, 4):
                    cell.number_format = "0"
            _style_range(ws, 1, r, 10, r, fill=TEAL_FILL if cand["is_winner"] else (ALT_ROW_FILL if r % 2 == 0 else None), font=FONT_DATA)
            for f_c in (4, 5, 8, 9):
                ws.cell(row=r, column=f_c).font = FONT_WINNER if cand["is_winner"] else FONT_FORMULA
            r += 1

    # =====================================================
    # LANGKAH 4: PENILAIAN KONTEKS DUA ARAH FLAIR & SKOR AKHIR
    # =====================================================
    r += 1
    r = _write_step_banner(ws, r, "LANGKAH 4: Perhitungan Konteks FLAIR (Forward & Backward) + Skor Akhir Terbobot", max_col=13)
    h4 = [
        "Token Asli",
        "Kandidat KBBI",
        "S_ejaan",
        "S_kamus",
        "Log-Prob Forward",
        "Exp Fwd",
        "P_fwd (Softmax)",
        "Log-Prob Backward",
        "Exp Bwd",
        "P_bwd (Softmax)",
        "S_flair (2 Arah)",
        "Skor Akhir",
        "Keputusan",
    ]

    step4_ranges: Dict[int, tuple[int, int]] = {}
    for tok in norm_tokens:
        # Banner konteks kiri & kanan untuk token ini
        ws.cell(
            row=r,
            column=1,
            value=(
                f'Token #{tok["index"] + 1}: "{tok["preprocessed"]}" | '
                f'Konteks Kiri (Forward ->): "{tok["left_context"] or "<awal>"}" | '
                f'Konteks Kanan (<- Backward): "{tok["right_context"] or "<akhir>"}"'
            ),
        )
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=13)
        _style_range(ws, 1, r, 13, r, fill=SUBHEADER_FILL, font=FONT_BOLD)
        r += 1

        for c_i, h in enumerate(h4, start=1):
            ws.cell(row=r, column=c_i, value=h)
        _style_range(ws, 1, r, 13, r, fill=HEADER_FILL, font=FONT_HEADER, align=Alignment(horizontal="center", wrap_text=True))
        ws.row_dimensions[r].height = 28
        r += 1

        cands = tok["candidates"]
        sr, er = r, r + len(cands) - 1
        step4_ranges[tok["index"]] = (sr, er)

        for c_idx, cand in enumerate(cands):
            s3_r = step3_cand_rows[(tok["index"], c_idx)]
            vals = [
                f"=A{s3_r}",
                f"=B{s3_r}",
                f"=I{s3_r}",
                f"=J{s3_r}",
                cand["forward_log_prob"],
                f"=EXP(E{r}-MAX($E${sr}:$E${er}))",
                f"=F{r}/SUM($F${sr}:$F${er})",
                cand["backward_log_prob"],
                f"=EXP(H{r}-MAX($H${sr}:$H${er}))",
                f"=I{r}/SUM($I${sr}:$I${er})",
                f"=0.5*G{r}+0.5*J{r}",
                f"=$C$6*K{r}+$C$7*C{r}+$C$8*D{r}",
                f'=IF(L{r}=MAX($L${sr}:$L${er}),"TERPILIH","-")',
            ]
            for c_i, v in enumerate(vals, start=1):
                cell = ws.cell(row=r, column=c_i, value=v)
                if 3 <= c_i <= 12:
                    cell.number_format = "0.0000"
            _style_range(ws, 1, r, 13, r, fill=TEAL_FILL if cand["is_winner"] else None, font=FONT_DATA)
            for f_c in (1, 2, 3, 4, 6, 7, 9, 10, 11, 12, 13):
                ws.cell(row=r, column=f_c).font = FONT_WINNER if cand["is_winner"] else FONT_FORMULA
            r += 1
        r += 1

    # =====================================================
    # LANGKAH 5: REKAP PEMENANG & SUSUN KALIMAT AKHIR
    # =====================================================
    r = _write_step_banner(ws, r, "LANGKAH 5: Rekap Kata Terpilih (INDEX/MATCH) & Susun Kalimat Baku KBBI", max_col=6)
    h5 = ["No", "Token Asli", "Status", "Kata Baku Terpilih (Rumus)", "Skor Akhir", "Keterangan"]
    for c_i, h in enumerate(h5, start=1):
        ws.cell(row=r, column=c_i, value=h)
    _style_range(ws, 1, r, 6, r, fill=HEADER_FILL, font=FONT_HEADER, align=Alignment(horizontal="center"))
    r += 1

    winner_cells: List[tuple[int, str]] = []
    for tok in tokens:
        s1_r = step1_rows[tok["index"]]
        s2_r = step2_rows[tok["index"]]
        if tok["index"] in step4_ranges:
            sr, er = step4_ranges[tok["index"]]
            chosen_formula = f"=INDEX(B{sr}:B{er},MATCH(MAX(L{sr}:L{er}),L{sr}:L{er},0))"
            score_formula = f"=MAX(L{sr}:L{er})"
            note = "Dipilih oleh FLAIR + Ejaan + Kamus"
        else:
            chosen_formula = f"=C{s1_r}"
            score_formula = "-"
            note = "Langsung dipertahankan (sudah baku)"

        vals = [f"=A{s1_r}", f"=B{s1_r}", f"=C{s2_r}", chosen_formula, score_formula, note]
        for c_i, v in enumerate(vals, start=1):
            cell = ws.cell(row=r, column=c_i, value=v)
            if c_i == 5 and isinstance(v, str) and v.startswith("="):
                cell.number_format = "0.0000"
        _style_range(ws, 1, r, 6, r, fill=TEAL_FILL if tok["changed"] else (ALT_ROW_FILL if r % 2 == 0 else None), font=FONT_DATA)
        ws.cell(row=r, column=4).font = FONT_WINNER
        if isinstance(score_formula, str) and score_formula.startswith("="):
            ws.cell(row=r, column=5).font = FONT_FORMULA

        winner_cells.append((tok["index"], f"D{r}"))
        r += 1

    # Baris akhir: gabungkan hasil Langkah 5 menjadi 1 kalimat baku utuh
    sentence_parts: List[str] = []
    for idx, cell_ref in winner_cells:
        tok = tokens[idx]
        w = tok["normalized"]
        if not sentence_parts:
            sentence_parts.append(cell_ref)
        elif w == "nya" or w in {".", ",", "!", "?", ":", ";", ")", "]", "}"}:
            sentence_parts[-1] = f"{sentence_parts[-1]}&{cell_ref}"
        else:
            sentence_parts.append(f'" "&{cell_ref}')

    final_sentence_formula = "=" + "&".join(sentence_parts) if sentence_parts else '=""'
    # Bersihkan '&&' menjadi '&' jika ada penggabungan berurutan
    final_sentence_formula = final_sentence_formula.replace("&&", "&")

    ws.cell(row=r, column=1, value="Kalimat Baku Akhir:")
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=3)
    ws.cell(row=r, column=4, value=final_sentence_formula)
    ws.merge_cells(start_row=r, start_column=4, end_row=r, end_column=6)
    _style_range(ws, 1, r, 6, r, fill=TEAL_FILL, font=FONT_WINNER)
    ws["H3"] = f"=D{r}"
    _style_range(ws, 7, 3, 13, 3, fill=TEAL_FILL, font=FONT_WINNER)

    # Atur lebar kolom agar rapi dan mudah dibaca di layar proyektor
    col_widths = {
        1: 18,
        2: 20,
        3: 20,
        4: 24,
        5: 17,
        6: 22,
        7: 17,
        8: 17,
        9: 16,
        10: 17,
        11: 16,
        12: 14,
        13: 14,
    }
    for col_idx, width in col_widths.items():
        ws.column_dimensions[get_column_letter(col_idx)].width = width


def build_simulation_workbook(
    analyses: List[Dict[str, Any]],
    title_note: str = "Simulasi Perhitungan Normalisasi FLAIR + KBBI",
) -> Workbook:
    """Bangun workbook Excel runtut 5 langkah (1 sheet untuk 1 komentar, atau multi-sheet untuk batch)."""
    wb = Workbook()
    if not analyses:
        ws = wb.active
        ws.title = "Simulasi_Perhitungan"
        ws["A1"] = title_note
        return wb

    for idx, analysis in enumerate(analyses):
        ws = wb.active if idx == 0 else wb.create_sheet()
        ws.title = "Simulasi_Perhitungan" if len(analyses) == 1 else f"Simulasi_{idx + 1}"
        _populate_single_sheet(ws, analysis)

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
