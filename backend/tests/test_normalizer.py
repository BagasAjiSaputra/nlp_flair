"""
End-to-end verification and benchmark script for the FLAIR + KBBI Normalizer.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from openpyxl import load_workbook  # noqa: E402
from app.excel_export import build_simulation_workbook, save_workbook  # noqa: E402
from app.flair_normalizer import FlairKbbiNormalizer  # noqa: E402


def main() -> None:
    data_dir = ROOT / "data"
    docs_dir = ROOT / "docs"
    eval_path = data_dir / "eval_comments.json"

    print("1. Initializing FlairKbbiNormalizer (CPU)...")
    engine = FlairKbbiNormalizer(data_dir, load_flair=True)
    print(f"   flair_loaded={engine.flair_loaded}, mode={engine.flair_mode}, device={engine.device}")
    print(f"   lexicon_stats={engine.lexicon.stats()}")
    assert engine.flair_loaded, "FLAIR id-forward & id-backward failed to load with decoder!"

    print("\n2. Testing Contextual Disambiguation ('mkn' -> makan vs makin)...")
    res_makan = engine.normalize("sy blm mkn dr pagi")
    res_makin = engine.normalize("mkn hari mkn macet jln ini")
    print(f"   'sy blm mkn dr pagi'         -> '{res_makan['normalized_text']}' ({res_makan['elapsed_ms']} ms)")
    print(f"   'mkn hari mkn macet jln ini' -> '{res_makin['normalized_text']}' ({res_makin['elapsed_ms']} ms)")

    for tok in res_makan["tokens"]:
        if tok["preprocessed"] == "mkn":
            print("   [mkn in 'sy blm mkn dr pagi'] top 3:", [(c["word"], c["forward_prob"], c["backward_prob"], c["flair_score"], c["final_score"]) for c in tok["candidates"][:3]])
    for tok in res_makin["tokens"]:
        if tok["preprocessed"] == "mkn":
            print("   [mkn in 'mkn hari mkn macet jln ini'] top 3:", [(c["word"], c["forward_prob"], c["backward_prob"], c["flair_score"], c["final_score"]) for c in tok["candidates"][:3]])

    print("\n2b. Testing Affix Skeleton, Vowel-Initial, Ambiguous 'pk', and OOV Name Preservation...")
    res_prb = engine.normalize("smg pk prbwo dibrkti slalu olh yng mha esa")
    res_pk2 = engine.normalize("sy pk sepatu br")
    print(f"   'smg pk prbwo dibrkti slalu olh yng mha esa' -> '{res_prb['normalized_text']}' ({res_prb['elapsed_ms']} ms)")
    print(f"   'sy pk sepatu br'                            -> '{res_pk2['normalized_text']}' ({res_pk2['elapsed_ms']} ms)")
    assert res_prb["normalized_text"] == "semoga pak prbwo diberkati selalu oleh yang maha esa"
    assert res_pk2["normalized_text"] == "saya pakai sepatu baru"

    print("\n3. Evaluating all 16 benchmark comments...")
    samples = json.loads(eval_path.read_text(encoding="utf-8"))
    exact = 0
    tok_accs = []
    for item in samples:
        res = engine.normalize(item["komentar_asli"])
        pred = res["normalized_text"].strip().lower()
        tgt = item["target_baku"].strip().lower()
        ok = pred == tgt
        if ok:
            exact += 1
        pt = pred.split()
        tt = tgt.split()
        matches = sum(1 for a, b in zip(pt, tt) if a == b)
        acc = matches / max(len(pt), len(tt), 1) * 100.0
        tok_accs.append(acc)
        status = "OK  " if ok else "DIFF"
        print(f"   [{status}] #{item['id']:02d} ({acc:5.1f}%) | '{item['komentar_asli']}' => '{pred}' (target: '{tgt}')")

    print(f"\n   Exact match: {exact}/{len(samples)} ({exact/len(samples)*100:.1f}%)")
    print(f"   Mean token accuracy: {sum(tok_accs)/len(tok_accs):.1f}%")

    print("\n4. Generating Master Presentation Excel Workbook (5-Sheet Format SIMULASI.xlsx)...")
    wb = build_simulation_workbook([res_makan, res_makin])
    xlsx_path = save_workbook(wb, docs_dir / "simulasi_perhitungan_flair_kbbi.xlsx")
    print(f"   Saved Excel: {xlsx_path}")

    wb_check = load_workbook(xlsx_path, data_only=False)
    expected_sheets = [
        "1_Input_&_Preprocessing",
        "2_Cek_KBBI_&_Kandidat",
        "3_Hitung_Ejaan_&_Kamus",
        "4_Hitung_FLAIR_2_Arah",
        "5_Skor_Akhir_&_Output",
    ]
    print("   Sheets:", wb_check.sheetnames)
    assert wb_check.sheetnames == expected_sheets
    formula_count = sum(
        1
        for sheet_name in wb_check.sheetnames
        for row in wb_check[sheet_name].iter_rows(values_only=True)
        for val in row
        if isinstance(val, str) and val.startswith("=")
    )
    print(f"   Active Excel formulas across 5 sheets: {formula_count}")
    assert formula_count > 100, "Expected live Excel formulas across 5 sheets!"


if __name__ == "__main__":
    main()

