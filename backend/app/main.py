"""
FastAPI Backend for Indonesian Social Media Text Normalization (FLAIR + KBBI V).
"""

from __future__ import annotations

import json
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import List

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel, Field

from app.excel_export import build_simulation_workbook, save_workbook, workbook_to_bytes
from app.flair_normalizer import FlairKbbiNormalizer

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data"
DOCS_DIR = BASE_DIR / "docs"
EVAL_DATASET_PATH = DATA_DIR / "eval_comments.json"

normalizer_instance: FlairKbbiNormalizer | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global normalizer_instance
    normalizer_instance = FlairKbbiNormalizer(DATA_DIR, load_flair=True)
    yield


app = FastAPI(
    title="NusaBaku FLAIR + KBBI API",
    description="API Normalisasi Teks Kata Tidak Baku Komentar Media Sosial menggunakan FLAIR dan KBBI V",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_normalizer() -> FlairKbbiNormalizer:
    if normalizer_instance is None:
        raise HTTPException(status_code=503, detail="Model FLAIR masih dimuat.")
    return normalizer_instance


class NormalizeRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=2000)


class BatchNormalizeRequest(BaseModel):
    texts: List[str] = Field(..., min_length=1, max_length=100)


@app.get("/api/status")
def get_status():
    engine = get_normalizer()
    return {
        "ready": True,
        "flair_loaded": engine.flair_loaded,
        "flair_models": ["id-forward", "id-backward"] if engine.flair_loaded else [],
        "device": engine.device,
        "lexicon_stats": engine.lexicon.stats(),
    }


@app.post("/api/normalize")
def normalize_comment(req: NormalizeRequest):
    engine = get_normalizer()
    return engine.normalize(req.text)


@app.post("/api/normalize-batch")
def normalize_batch(req: BatchNormalizeRequest):
    engine = get_normalizer()
    results = [engine.normalize(line) for line in req.texts if line.strip()]
    return {"results": results}


@app.post("/api/evaluate-batch")
def evaluate_batch():
    engine = get_normalizer()
    if not EVAL_DATASET_PATH.exists():
        raise HTTPException(status_code=404, detail="Dataset evaluasi tidak ditemukan.")

    with open(EVAL_DATASET_PATH, encoding="utf-8") as f:
        samples = json.load(f)

    t0 = time.perf_counter()
    rows = []
    exact_matches = 0
    acc_sum = 0.0

    for item in samples:
        res = engine.normalize(item["komentar_asli"])
        pred = res["normalized_text"].strip().lower()
        target = item["target_baku"].strip().lower()
        is_exact = pred == target
        if is_exact:
            exact_matches += 1

        pred_toks = pred.split()
        tgt_toks = target.split()
        matches = sum(1 for a, b in zip(pred_toks, tgt_toks) if a == b)
        tok_acc = (matches / max(len(tgt_toks), len(pred_toks), 1)) * 100.0
        acc_sum += tok_acc

        rows.append(
            {
                **item,
                "predicted_baku": res["normalized_text"],
                "exact_match": is_exact,
                "token_accuracy": round(tok_acc, 2),
                "elapsed_ms": res["elapsed_ms"],
                "normalized_tokens_count": res["stats"]["normalized_count"],
            }
        )

    total = len(rows) or 1
    return {
        "total_samples": len(rows),
        "exact_match_count": exact_matches,
        "exact_match_rate": round((exact_matches / total) * 100.0, 2),
        "avg_token_accuracy": round(acc_sum / total, 2),
        "total_elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        "results": rows,
    }


@app.post("/api/export-excel")
def export_excel(req: NormalizeRequest):
    engine = get_normalizer()
    analysis = engine.normalize(req.text)
    wb = build_simulation_workbook([analysis])
    content = workbook_to_bytes(wb)
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": 'attachment; filename="simulasi_perhitungan_flair_kbbi.xlsx"'
        },
    )


@app.post("/api/export-excel-batch")
def export_excel_batch(req: BatchNormalizeRequest):
    engine = get_normalizer()
    analyses = [engine.normalize(line) for line in req.texts if line.strip()]
    if not analyses:
        raise HTTPException(status_code=400, detail="Daftar komentar kosong.")
    wb = build_simulation_workbook(analyses)
    content = workbook_to_bytes(wb)
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": 'attachment; filename="simulasi_batch_flair_kbbi.xlsx"'
        },
    )


@app.get("/api/export-excel-presentation")
def export_presentation_excel():
    master_path = DOCS_DIR / "simulasi_perhitungan_flair_kbbi.xlsx"
    if master_path.exists():
        return Response(
            content=master_path.read_bytes(),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={
                "Content-Disposition": 'attachment; filename="simulasi_perhitungan_flair_kbbi.xlsx"'
            },
        )
    engine = get_normalizer()
    demo_texts = [
        "sy blm mkn dr pagi",
        "mkn hari mkn macet jln ini",
        "kmrn sy liat dia dgn tmn nya di kmpus",
    ]
    analyses = [engine.normalize(t) for t in demo_texts]
    wb = build_simulation_workbook(analyses)
    save_workbook(wb, master_path)
    return Response(
        content=workbook_to_bytes(wb),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": 'attachment; filename="simulasi_perhitungan_flair_kbbi.xlsx"'
        },
    )

