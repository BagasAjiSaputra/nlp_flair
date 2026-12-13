"""
Generator Workbook Simulasi Perhitungan Excel (.xlsx) Format 5 Sheet (Sesuai Flowchart).

Menghasilkan 5 sheet yang mengikuti tahapan flowchart dari input sampai output kalimat:
  1. 1_Input_&_Preprocessing : Parameter bobot, input komentar, tokenisasi & kerangka konsonan
  2. 2_Cek_KBBI_&_Kandidat  : Cek KBBI V & daftar kandidat yang dibangkitkan
  3. 3_Hitung_Ejaan_&_Kamus  : Rumus Edit Distance -> S_lev & Skor Pola Huruf (S_ejaan) + Prior Kamus
  4. 4_Hitung_FLAIR_2_Arah   : Softmax id-forward & id-backward + rata-rata S_flair
  5. 5_Skor_Akhir_&_Output   : Skor akhir terbobot, argmax (INDEX/MATCH), & output kalimat baku KBBI
"""

from __future__ import annotations

import re
from io import BytesIO
from pathlib import Path
from typing import Any, Dict, List, Tuple

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, Side
from openpyxl.utils import get_column_letter

SHEET_NAMES = [
    "1_Input_&_Preprocessing",
    "2_Cek_KBBI_&_Kandidat",
    "3_Hitung_Ejaan_&_Kamus",
    "4_Hitung_FLAIR_2_Arah",
    "5_Skor_Akhir_&_Output",
]

THIN_SIDE = Side(style="thin", color="000000")
CELL_BORDER = Border(left=THIN_SIDE, right=THIN_SIDE, top=THIN_SIDE, bottom=THIN_SIDE)

FONT_TITLE = Font(name="Calibri", size=13, bold=True)
FONT_SUBTITLE = Font(name="Calibri", size=11, bold=False)
FONT_BOLD = Font(name="Calibri", size=11, bold=True)
FONT_DATA = Font(name="Calibri", size=11, bold=False)


def _apply_table_style(
    ws,
    min_col: int,
    min_row: int,
    max_col: int,
    max_row: int,
    bold: bool = False,
    align_h: str | None = None,
    wrap_text: bool = False,
) -> None:
    font = FONT_BOLD if bold else FONT_DATA
    for row in ws.iter_rows(min_row=min_row, max_row=max_row, min_col=min_col, max_col=max_col):
        for cell in row:
            cell.border = CELL_BORDER
            cell.font = font
            if align_h is not None or wrap_text:
                cell.alignment = Alignment(horizontal=align_h, vertical="center" if wrap_text else None, wrap_text=wrap_text)


def _write_sheet_header(ws, title: str, subtitle: str) -> None:
    ws.views.sheetView[0].showGridLines = True
    ws["A1"] = title
    ws["A1"].font = FONT_TITLE
    ws["A2"] = subtitle
    ws["A2"].font = FONT_SUBTITLE


def _highlight_token_in_sentence(tokens: List[Dict[str, Any]], target_idx: int) -> str:
    parts: List[str] = []
    for t in tokens:
        txt = f"[{t['preprocessed']}]" if t["index"] == target_idx else t["preprocessed"]
        if not parts:
            parts.append(txt)
        elif t["preprocessed"] in {".", ",", "!", "?", ":", ";", ")", "]", "}"} or parts[-1] in {"(", "[", "{"}:
            parts[-1] += txt
        else:
            parts.append(txt)
    return " ".join(parts)


def _summarize_sources(candidates: List[Dict[str, Any]]) -> str:
    tags: List[str] = []
    for cand in candidates:
        for part in str(cand.get("source", "")).split("+"):
            cleaned = part.strip()
            if cleaned and cleaned not in tags:
                tags.append(cleaned)
    return " + ".join(tags[:3]) if tags else "Leksikon Kolokial + Pola Konsonan KBBI"


def _build_sheet1(ws, analyses: List[Dict[str, Any]]) -> None:
    _write_sheet_header(
        ws,
        "TAHAP 1 & 2 FLOWCHART: INPUT KOMENTAR, PREPROCESSING & TOKENISASI",
        "Alur: Mulai -> Input Komentar -> Normalisasi huruf berulang & pecah token (w1..wn) + Kerangka Konsonan.",
    )
    weights = analyses[0].get("weights", {"flair": 0.50, "spelling": 0.30, "lexicon": 0.20})

    # A. Parameter Bobot Sistem
    ws["A4"] = "A. Parameter Bobot Sistem"
    ws["A4"].font = FONT_BOLD
    for c_i, h in enumerate(["Komponen", "Bobot", "Keterangan"], start=1):
        ws.cell(5, c_i, h)
    _apply_table_style(ws, 1, 5, 3, 5, bold=True)

    weight_rows = [
        ("Skor Konteks FLAIR (S_flair)", float(weights["flair"]), "Rata-rata probabilitas arah maju (id-forward) & mundur (id-backward)"),
        ("Skor Pola Huruf / Ejaan (S_ejaan)", float(weights["spelling"]), "0.45*S_lev + 0.30*S_subseq + 0.15*S_skel + 0.10*S_awal"),
        ("Skor Prior Kamus (S_kamus)", float(weights["lexicon"]), "Dukungan kamus IndoCollex, Kamus Alay, dan Redirect KBBI V"),
    ]
    for idx, (label, val, desc) in enumerate(weight_rows, start=6):
        ws.cell(idx, 1, label)
        b_cell = ws.cell(idx, 2, val)
        b_cell.number_format = "0.00"
        ws.cell(idx, 3, desc)
        _apply_table_style(ws, 1, idx, 3, idx, bold=False, align_h="left")

    ws.cell(9, 1, "Total Bobot")
    ws.cell(9, 2, "=SUM(B6:B8)").number_format = "0.00"
    ws.cell(9, 3, "Harus bernilai 1.00")
    _apply_table_style(ws, 1, 9, 3, 9, bold=True, align_h="left")

    # B. Input Kalimat Komentar Uji
    ws["A11"] = "B. Input Kalimat Komentar Uji"
    ws["A11"].font = FONT_BOLD
    for c_i, h in enumerate(["No", "Kalimat Input", "Setelah Preprocessing", "Jumlah Token"], start=1):
        ws.cell(12, c_i, h)
    _apply_table_style(ws, 1, 12, 4, 12, bold=True)

    r = 13
    for s_idx, analysis in enumerate(analyses, start=1):
        ws.cell(r, 1, f"Kalimat {s_idx}")
        ws.cell(r, 2, analysis["input_text"])
        ws.cell(r, 3, analysis["preprocessed_text"])
        ws.cell(r, 4, len(analysis["tokens"]))
        _apply_table_style(ws, 1, r, 4, r, bold=False)
        r += 1

    # C. Hasil Tokenisasi & Kerangka Konsonan
    r += 1
    ws.cell(r, 1, "C. Hasil Tokenisasi & Kerangka Konsonan (Buang Huruf Vokal)").font = FONT_BOLD
    r += 1
    for c_i, h in enumerate(["Kalimat", "Urutan Token (wi)", "Token Asli", "Hasil Preprocessing", "Kerangka Konsonan"], start=1):
        ws.cell(r, c_i, h)
    _apply_table_style(ws, 1, r, 5, r, bold=True)
    r += 1

    for s_idx, analysis in enumerate(analyses, start=1):
        for tok in analysis["tokens"]:
            ws.cell(r, 1, f"Kalimat {s_idx}")
            ws.cell(r, 2, f"w{tok['index'] + 1}")
            ws.cell(r, 3, tok["original"])
            ws.cell(r, 4, tok["preprocessed"])
            ws.cell(r, 5, tok["consonant_skeleton"] or "-")
            _apply_table_style(ws, 1, r, 5, r, bold=False)
            r += 1

    max_sent_len = max((len(a["input_text"]) for a in analyses), default=20)
    for col_idx, width in {
        1: 38,
        2: max(28, min(max_sent_len + 4, 52)),
        3: max(58, min(max_sent_len + 4, 66)),
        4: 22,
        5: 22,
    }.items():
        ws.column_dimensions[get_column_letter(col_idx)].width = width


def _build_sheet2(ws, analyses: List[Dict[str, Any]]) -> Dict[Tuple[int, int], int]:
    _write_sheet_header(
        ws,
        "TAHAP 3 & 4 FLOWCHART: CEK KBBI V & PEMBANGKITAN KANDIDAT",
        "Cabang Flowchart: Jika token valid di KBBI V -> Pertahankan. Jika tidak -> Bangkitkan kandidat KBBI.",
    )
    headers = [
        "Kalimat",
        "Token (wi)",
        "Ada di KBBI V?",
        "Keputusan Flowchart",
        "Daftar Kandidat KBBI yang Dibangkitkan",
        "Sumber Kandidat / Alasan",
    ]
    for c_i, h in enumerate(headers, start=1):
        ws.cell(4, c_i, h)
    _apply_table_style(ws, 1, 4, 6, 4, bold=True, align_h="center")

    step2_token_row: Dict[Tuple[int, int], int] = {}
    r = 5
    for s_idx, analysis in enumerate(analyses, start=1):
        for tok in analysis["tokens"]:
            step2_token_row[(s_idx, tok["index"])] = r
            has_cands = bool(tok["candidates"])
            if tok["status"] == "baku_kbbi":
                ada_kbbi = "Ya"
            elif tok["status"] == "non_word":
                ada_kbbi = "Non-Kata"
            else:
                ada_kbbi = "Tidak"

            if has_cands:
                keputusan = "Masuk Hitung Kandidat (Sheet 3-5)"
                cand_list = ", ".join(c["word"] for c in tok["candidates"])
                source_note = _summarize_sources(tok["candidates"])
            else:
                if tok["status"] == "baku_kbbi":
                    keputusan = "Pertahankan Token (Baku KBBI)"
                elif tok["status"] == "non_word":
                    keputusan = "Pertahankan Token (Non-Kata)"
                elif tok["changed"]:
                    keputusan = f'Ubah Langsung -> "{tok["normalized"]}"'
                else:
                    keputusan = "Pertahankan Token (OOV)"
                cand_list = tok["normalized"] if tok["changed"] else "-"
                source_note = tok["reason"]

            for c_i, val in enumerate([f"Kalimat {s_idx}", tok["preprocessed"], ada_kbbi, keputusan, cand_list, source_note], start=1):
                ws.cell(r, c_i, val)
            _apply_table_style(ws, 1, r, 6, r, bold=False)
            r += 1

    for col_idx, width in {1: 14, 2: 18, 3: 16, 4: 36, 5: 46, 6: 42}.items():
        ws.column_dimensions[get_column_letter(col_idx)].width = width
    return step2_token_row


def _build_sheets_3_to_5(
    ws3,
    ws4,
    ws5,
    analyses: List[Dict[str, Any]],
    step2_token_row: Dict[Tuple[int, int], int],
) -> None:
    _write_sheet_header(
        ws3,
        "TAHAP 5 FLOWCHART: HITUNG SKOR POLA HURUF (S_ejaan) & PRIOR KAMUS (S_kamus)",
        "S_lev dan S_ejaan dihitung dengan rumus Excel aktif untuk setiap token yang dinormalisasi.",
    )
    _write_sheet_header(
        ws4,
        "TAHAP 6 FLOWCHART: EVALUASI KONTEKS DUA ARAH FLAIR (id-forward & id-backward)",
        "Menghitung P_fwd (kiri -> kanan), P_bwd (kanan -> kiri) dengan Softmax, lalu rata-rata menjadi S_flair.",
    )
    _write_sheet_header(
        ws5,
        "TAHAP 7 & 8 FLOWCHART: SKOR AKHIR, PEMILIHAN KANDIDAT (argmax) & OUTPUT KALIMAT",
        "Menggabungkan S_flair (Sheet 4) + S_ejaan & S_kamus (Sheet 3) dengan bobot di Sheet 1, lalu memilih skor tertinggi.",
    )

    h3 = ["Kalimat", "Kandidat KBBI", "Edit Dist (d)", "Max Len (L)", "S_lev = 1-(d/L)", "S_subseq", "S_skel", "S_awal", "S_ejaan", "S_kamus"]
    h4 = ["Kalimat", "Kandidat KBBI", "LogP Forward", "Exp Fwd", "P_fwd (Softmax)", "LogP Backward", "Exp Bwd", "P_bwd (Softmax)", "S_flair = 0.5*P_fwd + 0.5*P_bwd"]
    h5 = ["Kalimat", "Kandidat KBBI", "S_flair (Sheet 4)", "S_ejaan (Sheet 3)", "S_kamus (Sheet 3)", "Skor Akhir", "Keputusan"]

    for ws, headers in ((ws3, h3), (ws4, h4), (ws5, h5)):
        for c_i, h in enumerate(headers, start=1):
            ws.cell(4, c_i, h)
        _apply_table_style(ws, 1, 4, len(headers), 4, bold=True, align_h="center")

    curr_row = 5
    max_label_len = 36
    argmax_cell: Dict[Tuple[int, int], str] = {}

    for s_idx, analysis in enumerate(analyses, start=1):
        for tok in analysis["tokens"]:
            cands = tok["candidates"]
            if not cands:
                continue

            sr = curr_row
            er = sr + len(cands) - 1
            sum_r = er + 1
            argmax_cell[(s_idx, tok["index"])] = f"B{sum_r}"

            highlighted = _highlight_token_in_sentence(analysis["tokens"], tok["index"])
            label = f'Kalimat {s_idx}: "{highlighted}"'
            max_label_len = max(max_label_len, len(label) + 3)

            for c_idx, cand in enumerate(cands):
                r = sr + c_idx
                lbl = label if c_idx == 0 else None

                # Sheet 3: S_ejaan & S_kamus
                vals3 = [
                    lbl,
                    cand["word"],
                    cand["edit_distance"],
                    cand["max_len"],
                    f"=1-(C{r}/D{r})",
                    cand["subseq_ratio"],
                    cand["skeleton_match"],
                    cand["first_char_match"],
                    f"=0.45*E{r}+0.3*F{r}+0.15*G{r}+0.1*H{r}",
                    cand["lexicon_prior"],
                ]
                for c_i, val in enumerate(vals3, start=1):
                    cell = ws3.cell(r, c_i, val)
                    if 5 <= c_i <= 10:
                        cell.number_format = "0.0000"
                _apply_table_style(ws3, 1, r, 10, r, bold=False)

                # Sheet 4: Softmax FLAIR Forward & Backward
                vals4 = [
                    lbl,
                    f"='3_Hitung_Ejaan_&_Kamus'!B{r}",
                    cand["forward_log_prob"],
                    f"=EXP(C{r}-MAX($C${sr}:$C${er}))",
                    f"=D{r}/SUM($D${sr}:$D${er})",
                    cand["backward_log_prob"],
                    f"=EXP(F{r}-MAX($F${sr}:$F${er}))",
                    f"=G{r}/SUM($G${sr}:$G${er})",
                    f"=0.5*E{r}+0.5*H{r}",
                ]
                for c_i, val in enumerate(vals4, start=1):
                    cell = ws4.cell(r, c_i, val)
                    if 3 <= c_i <= 9:
                        cell.number_format = "0.0000"
                _apply_table_style(ws4, 1, r, 9, r, bold=False)

                # Sheet 5: Skor Akhir & Keputusan
                vals5 = [
                    lbl,
                    f"='3_Hitung_Ejaan_&_Kamus'!B{r}",
                    f"='4_Hitung_FLAIR_2_Arah'!I{r}",
                    f"='3_Hitung_Ejaan_&_Kamus'!I{r}",
                    f"='3_Hitung_Ejaan_&_Kamus'!J{r}",
                    f"='1_Input_&_Preprocessing'!$B$6*C{r}+'1_Input_&_Preprocessing'!$B$7*D{r}+'1_Input_&_Preprocessing'!$B$8*E{r}",
                    f'=IF(F{r}=MAX($F${sr}:$F${er}),"TERPILIH","-")',
                ]
                for c_i, val in enumerate(vals5, start=1):
                    cell = ws5.cell(r, c_i, val)
                    if 3 <= c_i <= 6:
                        cell.number_format = "0.0000"
                _apply_table_style(ws5, 1, r, 7, r, bold=False)

            # Baris ringkasan per blok kandidat (Sheet 3 tetap kosong agar baris antar-sheet tetap sejajar)
            ws4.cell(sum_r, 1, "Total Softmax:")
            ws4.cell(sum_r, 5, f"=SUM(E{sr}:E{er})").number_format = "0.00"
            ws4.cell(sum_r, 8, f"=SUM(H{sr}:H{er})").number_format = "0.00"
            _apply_table_style(ws4, 1, sum_r, 9, sum_r, bold=True)

            ws5.cell(sum_r, 1, "Kata Terpilih (argmax):")
            ws5.cell(sum_r, 2, f"=INDEX(B{sr}:B{er},MATCH(MAX(F{sr}:F{er}),F{sr}:F{er},0))")
            ws5.cell(sum_r, 6, f"=MAX(F{sr}:F{er})").number_format = "0.0000"
            _apply_table_style(ws5, 1, sum_r, 7, sum_r, bold=True)

            curr_row = sum_r + 1

    if curr_row == 5:
        for ws in (ws3, ws4, ws5):
            ws.cell(5, 1, "Semua token sudah baku KBBI (tidak memerlukan perhitungan kandidat).").font = FONT_DATA
        curr_row = 6

    # Rekap akhir kalimat di bagian bawah Sheet 5 (terhubung ke argmax & Sheet 2)
    out_r = curr_row + 2
    ws5.cell(out_r, 1, "HASIL AKHIR REKONSTRUKSI KALIMAT BAKU KBBI").font = FONT_BOLD
    out_r += 1
    for c_i, h in enumerate(["No", "Kalimat Asli (Input)", "Output Kalimat Baku KBBI", "Penjelasan Perubahan"], start=1):
        ws5.cell(out_r, c_i, h)
    _apply_table_style(ws5, 1, out_r, 4, out_r, bold=True)
    out_r += 1

    for s_idx, analysis in enumerate(analyses, start=1):
        parts: List[str] = []
        last_word = ""
        for tok in analysis["tokens"]:
            key = (s_idx, tok["index"])
            if key in argmax_cell:
                ref = argmax_cell[key]
            elif tok["preprocessed"] == tok["normalized"]:
                ref = f"'2_Cek_KBBI_&_Kandidat'!B{step2_token_row[key]}"
            else:
                escaped = tok["normalized"].replace('"', '""')
                ref = f'"{escaped}"'

            w = tok["normalized"]
            if not parts:
                parts.append(ref)
            elif (w == "nya" and re.search(r"[a-zA-Z]$", last_word)) or w in {".", ",", "!", "?", ":", ";", ")", "]", "}"} or last_word in {"(", "[", "{"}:
                parts[-1] = f"{parts[-1]}&{ref}"
            else:
                parts.append(f'" "&{ref}')
            last_word = w

        sentence_formula = ("=" + "&".join(parts)).replace("&&", "&") if parts else '=""'
        if len(sentence_formula) > 7500:
            sentence_formula = analysis["normalized_text"]
        changes = [f"{t['original']}->{t['normalized']}" for t in analysis["tokens"] if t["changed"]]
        explanation = ", ".join(changes) if changes else "Semua kata sudah baku KBBI"

        ws5.cell(out_r, 1, f"Kalimat {s_idx}")
        ws5.cell(out_r, 2, analysis["input_text"])
        ws5.cell(out_r, 3, sentence_formula)
        ws5.cell(out_r, 4, explanation)
        _apply_table_style(ws5, 1, out_r, 4, out_r, bold=False, wrap_text=True)
        out_r += 1

    col_a_width = min(max_label_len, 56)
    for col_idx, width in {1: col_a_width, 2: 18, 3: 14, 4: 14, 5: 18, 6: 12, 7: 12, 8: 12, 9: 14, 10: 14}.items():
        ws3.column_dimensions[get_column_letter(col_idx)].width = width
    for col_idx, width in {1: col_a_width, 2: 18, 3: 15, 4: 14, 5: 18, 6: 15, 7: 14, 8: 18, 9: 30}.items():
        ws4.column_dimensions[get_column_letter(col_idx)].width = width
    for col_idx, width in {1: col_a_width, 2: 28, 3: 34, 4: 44, 5: 18, 6: 16, 7: 16}.items():
        ws5.column_dimensions[get_column_letter(col_idx)].width = width


def build_simulation_workbook(
    analyses: List[Dict[str, Any]],
    title_note: str = "Simulasi Perhitungan Normalisasi FLAIR + KBBI",
) -> Workbook:
    """Bangun workbook Excel 5 sheet sesuai tahapan flowchart dan format SIMULASI.xlsx."""
    wb = Workbook()
    if not analyses:
        ws = wb.active
        ws.title = SHEET_NAMES[0]
        ws["A1"] = title_note
        return wb

    sheets = [wb.active] + [wb.create_sheet() for _ in SHEET_NAMES[1:]]
    for ws, title in zip(sheets, SHEET_NAMES):
        ws.title = title

    _build_sheet1(sheets[0], analyses)
    step2_token_row = _build_sheet2(sheets[1], analyses)
    _build_sheets_3_to_5(sheets[2], sheets[3], sheets[4], analyses, step2_token_row)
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
