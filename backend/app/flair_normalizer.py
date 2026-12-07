"""
Mesin Normalisasi Teks Komentar Media Sosial (Algoritma FLAIR + KBBI V).

Alur utama (4 tahap):
1. Preprocessing & Tokenisasi: pecah kalimat menjadi token dan rapikan huruf berulang.
2. Deteksi KBBI & Kandidat: kata baku dipertahankan; kata tidak baku dicarikan kandidat KBBI.
3. Penilaian Konteks Dua Arah FLAIR:
   - Forward LM (`id-forward`) membaca konteks kiri -> kanan.
   - Backward LM (`id-backward`) membaca konteks kanan -> kiri.
4. Penggabungan Skor & Rekonstruksi Kalimat Baku.
"""

from __future__ import annotations

import math
import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import torch
import torch.nn.functional as F

from app.lexicon import CandidateItem, LexiconManager, consonant_skeleton

# Bobot penilaian (terhubung dengan Sheet 1 pada simulasi Excel)
WEIGHT_FLAIR = 0.50
WEIGHT_SPELLING = 0.30
WEIGHT_LEXICON = 0.20
UNIGRAM_ALPHA = 0.45


def tokenize_with_spacing(text: str) -> List[str]:
    """Pecah kalimat komentar menjadi kata, angka/entitas sosial, dan tanda baca."""
    pattern = r"https?://\S+|@\w+|#\w+|[A-Za-z]+(?:-[A-Za-z]+)*2?[A-Za-z]*|\d+(?:[.,]\d+)*|[^\w\s]"
    return re.findall(pattern, text)


def reduce_elongation(word: str, lexicon: LexiconManager) -> str:
    """Rapikan huruf berulang (contoh: 'bgttt' -> 'bgt', 'halloo' -> 'halo')."""
    low = word.lower()
    if lexicon.is_kbbi_affixed_valid(low)[0] or low in lexicon.slang_counts:
        return low

    one = re.sub(r"(.)\1{2,}", r"\1", low)
    two = re.sub(r"(.)\1{2,}", r"\1\1", low)
    if one != low:
        if lexicon.is_kbbi_affixed_valid(one)[0] or one in lexicon.slang_counts or one in lexicon.colloquial_bridge:
            return one
        if lexicon.is_kbbi_affixed_valid(two)[0] or two in lexicon.slang_counts:
            return two
        return one

    dbl = re.sub(r"(.)\1+", r"\1", low)
    if dbl != low and (lexicon.is_kbbi_affixed_valid(dbl)[0] or dbl in lexicon.slang_counts):
        return dbl
    return low


def expand_numeric_reduplication(word: str) -> Optional[str]:
    """Ubah kata ulang angka '2' menjadi tanda hubung (contoh: 'kata2' -> 'kata-kata')."""
    m = re.fullmatch(r"([a-z]{2,})2([a-z]*)", word.lower())
    return f"{m.group(1)}-{m.group(1)}{m.group(2)}" if m else None


def _softmax(values: List[float]) -> List[float]:
    """Hitung Softmax stabil numerik untuk mengubah log-probabilitas menjadi peluang (jumlah = 1)."""
    if not values:
        return []
    m = max(values)
    exps = [math.exp(v - m) for v in values]
    total = sum(exps) or 1.0
    return [e / total for e in exps]


class FlairKbbiNormalizer:
    """Mesin normalisasi hybrid FLAIR (Forward-Backward Character LM) + KBBI V."""

    def __init__(self, data_dir: str | Path, load_flair: bool = True):
        self.lexicon = LexiconManager(data_dir)
        self.flair_loaded = False
        self.flair_mode = "Kamus + Pola Konsonan (Tanpa FLAIR)"
        self.device = "cpu"
        self.fwd_lm = None
        self.bwd_lm = None
        self._unigram_cache: Dict[str, Tuple[float, float]] = {}

        if load_flair:
            import flair
            from flair.embeddings import FlairEmbeddings

            if not torch.cuda.is_available():
                flair.device = torch.device("cpu")
            self.device = str(flair.device)

            self.fwd_lm = FlairEmbeddings("id-forward", has_decoder=True).lm.eval()
            self.bwd_lm = FlairEmbeddings("id-backward", has_decoder=True).lm.eval()
            if self.fwd_lm.decoder is not None and self.bwd_lm.decoder is not None:
                self.flair_loaded = True
                self.flair_mode = "FLAIR id-forward & id-backward (Bi-CharLM)"

    def _score_span_lm(self, lm: Any, prefix_text: str, spans: List[str]) -> List[float]:
        """Hitung rata-rata log-probabilitas per karakter untuk setiap kandidat setelah prefix_text."""
        if lm is None or lm.decoder is None or not spans:
            return [-3.5 for _ in spans]

        dictionary = lm.dictionary
        device = next(lm.parameters()).device
        pad_idx = dictionary.get_idx_for_item(" ")
        prefix_text = prefix_text or "\n"

        with torch.no_grad():
            # Jalankan LSTM sekali pada prefix konteks agar cepat di CPU
            hidden = lm.init_hidden(1)
            if len(prefix_text) > 1:
                pref_ids = [dictionary.get_idx_for_item(ch) for ch in prefix_text[:-1]]
                _, hidden = lm.forward(torch.tensor(pref_ids, dtype=torch.long, device=device).unsqueeze(1), hidden, decode=False)

            last_idx = dictionary.get_idx_for_item(prefix_text[-1])
            batch_hidden = tuple(h.expand(-1, len(spans), -1).contiguous() for h in hidden)

            max_len = max(len(s) for s in spans)
            in_seqs, tgt_seqs, lengths = [], [], []
            for span in spans:
                ids = [dictionary.get_idx_for_item(ch) for ch in span]
                pad = [pad_idx] * (max_len - len(ids))
                in_seqs.append(([last_idx] + ids[:-1]) + pad)
                tgt_seqs.append(ids + pad)
                lengths.append(len(ids))

            inp_t = torch.tensor(in_seqs, dtype=torch.long, device=device).transpose(0, 1)
            tgt_t = torch.tensor(tgt_seqs, dtype=torch.long, device=device).transpose(0, 1)

            decoded, _, _ = lm.forward(inp_t, batch_hidden, decode=True)
            log_probs = F.log_softmax(decoded, dim=-1).gather(-1, tgt_t.unsqueeze(-1)).squeeze(-1)

            return [
                round(log_probs[:n, i].mean().item(), 4) if n > 0 else -5.0
                for i, n in enumerate(lengths)
            ]

    def _score_candidates_bidirectional(
        self, left_tokens: List[str], right_tokens: List[str], candidates: List[str]
    ) -> Tuple[List[float], List[float]]:
        """Skor konteks 2 arah (id-forward & id-backward) dengan penyesuaian PMI unigram."""
        left_win = [t for t in left_tokens[-4:] if t]
        right_win = [t for t in right_tokens[:4] if t]
        left_str, right_str = " ".join(left_win), " ".join(right_win)
        next_tok = right_win[0] if right_win else ""
        prev_tok = left_win[-1] if left_win else ""

        # Forward: baca kiri -> kanan
        fwd_raw = self._score_span_lm(
            self.fwd_lm,
            f"\n{left_str} " if left_str else "\n",
            [f"{c} {next_tok}" if next_tok else f"{c}\n" for c in candidates],
        )
        # Backward: baca kanan -> kiri (string dibalik)
        bwd_raw = self._score_span_lm(
            self.bwd_lm,
            f"\n{right_str[::-1]} " if right_str else "\n",
            [f"{c[::-1]} {prev_tok[::-1]}" if prev_tok else f"{c[::-1]}\n" for c in candidates],
        )

        # Kurangi bias frekuensi kata dasar (unigram baseline)
        missing = [c for c in candidates if c not in self._unigram_cache]
        if missing:
            fb = self._score_span_lm(self.fwd_lm, "\n", [f"{c}\n" for c in missing])
            bb = self._score_span_lm(self.bwd_lm, "\n", [f"{c[::-1]}\n" for c in missing])
            for c, f_val, b_val in zip(missing, fb, bb):
                self._unigram_cache[c] = (f_val, b_val)

        fwd_lps = [round(r - UNIGRAM_ALPHA * self._unigram_cache[c][0], 4) for r, c in zip(fwd_raw, candidates)]
        bwd_lps = [round(r - UNIGRAM_ALPHA * self._unigram_cache[c][1], 4) for r, c in zip(bwd_raw, candidates)]
        return fwd_lps, bwd_lps

    def _prepare_tokens(self, text: str) -> List[Dict[str, Any]]:
        """Langkah 1 & 2: Tokenisasi, preprocessing huruf berulang, dan cek KBBI."""
        items: List[Dict[str, Any]] = []
        for idx, tok in enumerate(tokenize_with_spacing(text)):
            if not re.search(r"[A-Za-z]", tok) or tok.startswith(("http", "@", "#")):
                items.append({"index": idx, "original": tok, "preprocessed": tok, "status": "non_word", "reason": "Tanda baca / angka / entitas sosial", "needs_norm": False, "candidates": [], "draft_word": tok})
                continue

            redup = expand_numeric_reduplication(tok)
            if redup:
                items.append({"index": idx, "original": tok, "preprocessed": tok.lower(), "status": "singkatan_gaul", "reason": "Singkatan reduplikasi angka '2' -> tanda hubung KBBI", "needs_norm": False, "candidates": [], "draft_word": redup})
                continue

            prep = reduce_elongation(tok, self.lexicon)
            cls_info = self.lexicon.classify_token(prep)
            if not cls_info["needs_normalization"]:
                items.append({"index": idx, "original": tok, "preprocessed": prep, "status": str(cls_info["status"]), "reason": str(cls_info["reason"]), "needs_norm": False, "candidates": [], "draft_word": prep})
            else:
                cands: List[CandidateItem] = self.lexicon.generate_candidates(prep, max_candidates=6)
                items.append({"index": idx, "original": tok, "preprocessed": prep, "status": str(cls_info["status"]), "reason": str(cls_info["reason"]), "needs_norm": True, "candidates": cands, "draft_word": cands[0].word if cands else prep})
        return items

    def _score_token(self, idx: int, item: Dict[str, Any], resolved: List[str]) -> Dict[str, Any]:
        """Langkah 3: Hitung skor FLAIR & ejaan seluruh kandidat untuk satu token."""
        left_ctx = [t for t in resolved[max(0, idx - 4) : idx] if re.search(r"[a-zA-Z0-9]", t)]
        right_ctx = [t for t in resolved[idx + 1 : idx + 5] if re.search(r"[a-zA-Z0-9]", t)]

        if not item["needs_norm"] or not item["candidates"]:
            word = item["draft_word"]
            resolved[idx] = word
            return {
                "index": idx,
                "original": item["original"],
                "preprocessed": item["preprocessed"],
                "normalized": word,
                "status": item["status"],
                "reason": item["reason"],
                "changed": word.lower() != item["original"].lower(),
                "consonant_skeleton": consonant_skeleton(item["preprocessed"]) if re.search(r"[a-zA-Z]", item["preprocessed"]) else "",
                "left_context": " ".join(left_ctx),
                "right_context": " ".join(right_ctx),
                "candidates": [],
            }

        cands: List[CandidateItem] = item["candidates"]
        fwd_lps, bwd_lps = self._score_candidates_bidirectional(left_ctx, right_ctx, [c.word for c in cands])
        fwd_probs, bwd_probs = _softmax(fwd_lps), _softmax(bwd_lps)

        scored: List[Dict[str, Any]] = []
        for i, c in enumerate(cands):
            s_flair = 0.5 * fwd_probs[i] + 0.5 * bwd_probs[i]
            s_spell = c.spelling_metrics["spelling_score"]
            final = WEIGHT_FLAIR * s_flair + WEIGHT_SPELLING * s_spell + WEIGHT_LEXICON * c.lexicon_prior
            scored.append({
                "word": c.word,
                "source": c.source,
                "in_kbbi": c.in_kbbi,
                **c.spelling_metrics,
                "lexicon_prior": round(c.lexicon_prior, 4),
                "forward_log_prob": round(fwd_lps[i], 4),
                "backward_log_prob": round(bwd_lps[i], 4),
                "forward_prob": round(fwd_probs[i], 4),
                "backward_prob": round(bwd_probs[i], 4),
                "flair_score": round(s_flair, 4),
                "final_score": round(final, 4),
                "confidence_pct": 0.0,
                "is_winner": False,
            })

        total = sum(x["final_score"] for x in scored) or 1.0
        best_i = max(range(len(scored)), key=lambda i: scored[i]["final_score"])
        for i, sc in enumerate(scored):
            sc["confidence_pct"] = round((sc["final_score"] / total) * 100.0, 2)
            sc["is_winner"] = i == best_i

        scored.sort(key=lambda x: -x["final_score"])
        winner = scored[0]["word"] if scored else item["preprocessed"]
        resolved[idx] = winner

        return {
            "index": idx,
            "original": item["original"],
            "preprocessed": item["preprocessed"],
            "normalized": winner,
            "status": item["status"],
            "reason": item["reason"],
            "changed": winner.lower() != item["original"].lower(),
            "consonant_skeleton": consonant_skeleton(item["preprocessed"]),
            "left_context": " ".join(left_ctx),
            "right_context": " ".join(right_ctx),
            "candidates": scored,
        }

    def normalize(self, text: str) -> Dict[str, Any]:
        """Jalankan pipeline normalisasi lengkap dan kembalikan detail skor untuk UI & Excel."""
        t0 = time.perf_counter()
        items = self._prepare_tokens(text)
        resolved = [x["draft_word"] for x in items]
        initial_draft = list(resolved)

        # Pass 1: evaluasi awal semua token
        outputs = [self._score_token(i, item, resolved) for i, item in enumerate(items)]

        # Pass 2 selektif: evaluasi ulang token jika kata tetangga kanannya berubah di Pass 1
        for i, item in enumerate(items):
            if item["needs_norm"] and len(item["candidates"]) > 1:
                if any(resolved[j] != initial_draft[j] for j in range(i + 1, min(len(items), i + 5))):
                    outputs[i] = self._score_token(i, item, resolved)
                    continue
            outputs[i]["left_context"] = " ".join(t for t in resolved[max(0, i - 4) : i] if re.search(r"[a-zA-Z0-9]", t))
            outputs[i]["right_context"] = " ".join(t for t in resolved[i + 1 : i + 5] if re.search(r"[a-zA-Z0-9]", t))

        # Langkah 4: Rekonstruksi kalimat baku
        normalized_text = self._reconstruct_sentence(outputs)
        return {
            "input_text": text,
            "preprocessed_text": " ".join(t["preprocessed"] for t in outputs),
            "normalized_text": normalized_text,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "flair_mode": self.flair_mode,
            "weights": {"flair": WEIGHT_FLAIR, "spelling": WEIGHT_SPELLING, "lexicon": WEIGHT_LEXICON},
            "stats": {
                "total_tokens": len(outputs),
                "baku_count": sum(1 for t in outputs if t["status"] == "baku_kbbi"),
                "normalized_count": sum(1 for t in outputs if t["changed"]),
            },
            "tokens": outputs,
        }

    @staticmethod
    def _reconstruct_sentence(tokens: List[Dict[str, Any]]) -> str:
        parts: List[str] = []
        for tok in tokens:
            w = tok["normalized"]
            if not parts:
                parts.append(w)
            elif w == "nya" and re.search(r"[a-zA-Z]$", parts[-1]):
                parts[-1] += "nya"
            elif w in {".", ",", "!", "?", ":", ";", ")", "]", "}"} or parts[-1] in {"(", "[", "{"}:
                parts[-1] += w
            else:
                parts.append(w)
        return " ".join(parts)
