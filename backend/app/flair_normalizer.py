"""
Bidirectional FLAIR + KBBI Lexical Normalization Engine.

Uses Flair's pre-trained Indonesian forward and backward Character-level LSTM
Language Models (`id-forward` and `id-backward`) alongside KBBI V dictionary
checks, consonant-skeleton candidate generation, and Levenshtein spelling metrics.
"""

from __future__ import annotations

import math
import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import torch
import torch.nn.functional as F

from app.lexicon import (
    COLLOQUIAL_TO_FORMAL_BRIDGE,
    LexiconManager,
    consonant_skeleton,
)

# Weights matching Sheet 1 of the Excel simulation
WEIGHT_FLAIR = 0.50
WEIGHT_SPELLING = 0.30
WEIGHT_LEXICON = 0.20
UNIGRAM_ALPHA = 0.45


def tokenize_with_spacing(text: str) -> List[str]:
    """Split text into word tokens and punctuation tokens cleanly."""
    # Match URLs, @mentions, #hashtags, hyphenated/number-reduplicated words, numbers, or punctuation
    pattern = r"https?://\S+|@\w+|#\w+|[A-Za-z]+(?:-[A-Za-z]+)*2?[A-Za-z]*|\d+(?:[.,]\d+)*|[^\w\s]"
    return re.findall(pattern, text)


def reduce_elongation(word: str, lexicon: LexiconManager) -> str:
    """Normalize repeated-character elongations (e.g., 'bgttt' -> 'bgt', 'maaaaf' -> 'maaf')."""
    low = word.lower()
    if lexicon.is_kbbi_affixed_valid(low)[0] or low in lexicon.slang_counts:
        return low

    # Check if 2+ consecutive identical letters exist
    collapsed_one = re.sub(r"(.)\1{2,}", r"\1", low)
    collapsed_two = re.sub(r"(.)\1{2,}", r"\1\1", low)

    if collapsed_one != low:
        if (
            lexicon.is_kbbi_affixed_valid(collapsed_one)[0]
            or collapsed_one in lexicon.slang_counts
            or collapsed_one in COLLOQUIAL_TO_FORMAL_BRIDGE
        ):
            return collapsed_one
        if (
            lexicon.is_kbbi_affixed_valid(collapsed_two)[0]
            or collapsed_two in lexicon.slang_counts
        ):
            return collapsed_two
        return collapsed_one

    # Also handle 2-letter elongation like 'halloo' -> 'halo', 'aminn' -> 'amin'
    collapsed_double = re.sub(r"(.)\1+", r"\1", low)
    if (
        collapsed_double != low
        and not lexicon.is_kbbi_affixed_valid(low)[0]
        and low not in lexicon.slang_counts
        and (
            lexicon.is_kbbi_affixed_valid(collapsed_double)[0]
            or collapsed_double in lexicon.slang_counts
        )
    ):
        return collapsed_double

    return low


def expand_numeric_reduplication(word: str) -> Optional[str]:
    """Handle Indonesian shorthand reduplication with '2', e.g., 'kata2' -> 'kata-kata', 'teman2nya' -> 'teman-temannya'."""
    m = re.fullmatch(r"([a-z]{2,})2([a-z]*)", word.lower())
    if not m:
        return None
    root, suffix = m.group(1), m.group(2)
    return f"{root}-{root}{suffix}"


def _softmax_list(values: List[float]) -> List[float]:
    if not values:
        return []
    m = max(values)
    exps = [math.exp(v - m) for v in values]
    total = sum(exps) or 1.0
    return [e / total for e in exps]


class FlairKbbiNormalizer:
    """Normalizer combining KBBI V morphology/skeleton matching with FLAIR Forward & Backward LMs."""

    def __init__(self, data_dir: str | Path, load_flair: bool = True):
        self.lexicon = LexiconManager(data_dir)
        self.flair_loaded = False
        self.flair_mode = "Kamus + Pola Konsonan (Tanpa FLAIR)"
        self.device = "cpu"
        self.fwd_lm = None
        self.bwd_lm = None
        self._unigram_cache: Dict[str, Tuple[float, float]] = {}

        if load_flair:
            self._init_flair_models()

    def _init_flair_models(self) -> None:
        import flair
        from flair.embeddings import FlairEmbeddings

        # Force CPU gently if no CUDA available (fits laptop i7-8665U hardware)
        if not torch.cuda.is_available():
            flair.device = torch.device("cpu")
        self.device = str(flair.device)

        fwd_emb = FlairEmbeddings("id-forward", has_decoder=True)
        bwd_emb = FlairEmbeddings("id-backward", has_decoder=True)
        self.fwd_lm = fwd_emb.lm
        self.bwd_lm = bwd_emb.lm
        self.fwd_lm.eval()
        self.bwd_lm.eval()

        if self.fwd_lm.decoder is not None and self.bwd_lm.decoder is not None:
            self.flair_loaded = True
            self.flair_mode = "FLAIR id-forward & id-backward (Bi-CharLM)"
        else:
            self.flair_loaded = False
            self.flair_mode = "FLAIR Embedding Fallback"

    def _score_span_lm(
        self,
        lm: Any,
        prefix_text: str,
        candidate_spans: List[str],
    ) -> List[float]:
        """
        Compute mean per-character log-probability for each candidate_span
        conditioned on prefix_text using Flair's Character LanguageModel.

        For Forward LM: prefix_text = "\\n<left_context> ", span = "<candidate> <next_word>"
        For Backward LM: prefix_text = "\\n<reversed_right_context> ", span = "<reversed_candidate> <reversed_prev_word>"
        """
        if lm is None or lm.decoder is None or not candidate_spans:
            return [-3.5 for _ in candidate_spans]

        dictionary = lm.dictionary
        device = next(lm.parameters()).device
        pad_idx = dictionary.get_idx_for_item(" ")

        with torch.no_grad():
            # 1. Run prefix ONCE (shared across all candidates)
            if len(prefix_text) < 1:
                prefix_text = "\n"

            hidden = lm.init_hidden(1)
            if len(prefix_text) > 1:
                pref_indices = [dictionary.get_idx_for_item(ch) for ch in prefix_text[:-1]]
                pref_tensor = torch.tensor(pref_indices, dtype=torch.long, device=device).unsqueeze(1)
                _, hidden = lm.forward(pref_tensor, hidden, decode=False)

            last_prefix_char = prefix_text[-1]
            last_prefix_idx = dictionary.get_idx_for_item(last_prefix_char)

            # Replicate hidden state for batch of K candidates
            bsz = len(candidate_spans)
            batch_hidden = tuple(
                h.expand(-1, bsz, -1).contiguous() for h in hidden
            )

            # Build batched input & target character sequences
            # At step t, input is [last_prefix_char] + span[:-1], target is span
            max_span_len = max(len(s) for s in candidate_spans)
            in_seqs: List[List[int]] = []
            tgt_seqs: List[List[int]] = []
            lengths: List[int] = []

            for span in candidate_spans:
                span_indices = [dictionary.get_idx_for_item(ch) for ch in span]
                inp = [last_prefix_idx] + span_indices[:-1]
                pad_needed = max_span_len - len(span_indices)
                inp_padded = inp + [pad_idx] * pad_needed
                tgt_padded = span_indices + [pad_idx] * pad_needed
                in_seqs.append(inp_padded)
                tgt_seqs.append(tgt_padded)
                lengths.append(len(span_indices))

            # Shape [seq_len, bsz]
            inp_tensor = torch.tensor(in_seqs, dtype=torch.long, device=device).transpose(0, 1)
            tgt_tensor = torch.tensor(tgt_seqs, dtype=torch.long, device=device).transpose(0, 1)

            decoded, _, _ = lm.forward(inp_tensor, batch_hidden, decode=True)
            log_probs = F.log_softmax(decoded, dim=-1)

            # Gather log-prob of true next character at each position
            token_lp = log_probs.gather(dim=-1, index=tgt_tensor.unsqueeze(-1)).squeeze(-1)

            results: List[float] = []
            for b_idx, span_len in enumerate(lengths):
                if span_len <= 0:
                    results.append(-5.0)
                else:
                    mean_lp = token_lp[:span_len, b_idx].mean().item()
                    results.append(round(mean_lp, 4))
            return results

    def _get_unigram_baselines(self, candidates: List[str]) -> Tuple[List[float], List[float]]:
        """Return cached context-free forward/backward log-probabilities for unigram normalization."""
        missing = [c for c in candidates if c not in self._unigram_cache]
        if missing:
            fwd_base = self._score_span_lm(self.fwd_lm, "\n", [f"{c}\n" for c in missing])
            bwd_base = self._score_span_lm(self.bwd_lm, "\n", [f"{c[::-1]}\n" for c in missing])
            for c, fb, bb in zip(missing, fwd_base, bwd_base):
                self._unigram_cache[c] = (fb, bb)
        return (
            [self._unigram_cache[c][0] for c in candidates],
            [self._unigram_cache[c][1] for c in candidates],
        )

    def _score_candidates_bidirectional(
        self,
        left_tokens: List[str],
        right_tokens: List[str],
        candidates: List[str],
    ) -> Tuple[List[float], List[float]]:
        """
        Evaluate every candidate using both `id-forward` and `id-backward`.
        Uses PMI-adjusted log-probability (context log-prob minus alpha * unigram baseline)
        so frequent words do not unfairly dominate contextually fitting words.
        """
        left_window = [t for t in left_tokens[-6:] if t]
        right_window = [t for t in right_tokens[:6] if t]

        left_str = " ".join(left_window)
        right_str = " ".join(right_window)

        next_tok = right_window[0] if right_window else ""
        prev_tok = left_window[-1] if left_window else ""

        # Forward pass: prefix = "\n<left_str> " (or "\n"), evaluate "<cand> <next_tok>"
        fwd_prefix = f"\n{left_str} " if left_str else "\n"
        fwd_spans = [
            f"{cand} {next_tok}" if next_tok else f"{cand}\n"
            for cand in candidates
        ]
        fwd_raw = self._score_span_lm(self.fwd_lm, fwd_prefix, fwd_spans)

        # Backward pass: Flair backward LM reads reversed strings right-to-left.
        bwd_prefix = f"\n{right_str[::-1]} " if right_str else "\n"
        bwd_spans = [
            f"{cand[::-1]} {prev_tok[::-1]}" if prev_tok else f"{cand[::-1]}\n"
            for cand in candidates
        ]
        bwd_raw = self._score_span_lm(self.bwd_lm, bwd_prefix, bwd_spans)

        fwd_base, bwd_base = self._get_unigram_baselines(candidates)
        fwd_lps = [round(r - UNIGRAM_ALPHA * b, 4) for r, b in zip(fwd_raw, fwd_base)]
        bwd_lps = [round(r - UNIGRAM_ALPHA * b, 4) for r, b in zip(bwd_raw, bwd_base)]

        return fwd_lps, bwd_lps

    def normalize(self, text: str) -> Dict[str, Any]:
        """Run full 5-stage normalization pipeline and return transparent token-level details."""
        t0 = time.perf_counter()
        raw_tokens = tokenize_with_spacing(text)

        # Stage 1 & 2: Preprocessing + KBBI detection + Candidate generation
        draft_items: List[Dict[str, Any]] = []
        for idx, tok in enumerate(raw_tokens):
            if not re.search(r"[A-Za-z]", tok) or tok.startswith(("http", "@", "#")):
                draft_items.append(
                    {
                        "index": idx,
                        "original": tok,
                        "preprocessed": tok,
                        "status": "non_word",
                        "reason": "Tanda baca / angka / entitas sosial",
                        "needs_norm": False,
                        "candidates": [],
                        "draft_word": tok,
                    }
                )
                continue

            # Check numeric reduplication ('kata2' -> 'kata-kata')
            redup = expand_numeric_reduplication(tok)
            if redup:
                draft_items.append(
                    {
                        "index": idx,
                        "original": tok,
                        "preprocessed": tok.lower(),
                        "status": "singkatan_gaul",
                        "reason": "Singkatan reduplikasi angka '2' -> tanda hubung KBBI",
                        "needs_norm": False,
                        "candidates": [],
                        "draft_word": redup,
                        "forced_normalized": redup,
                    }
                )
                continue

            prep = reduce_elongation(tok, self.lexicon)
            cls_info = self.lexicon.classify_token(prep)

            if not cls_info["needs_normalization"]:
                draft_items.append(
                    {
                        "index": idx,
                        "original": tok,
                        "preprocessed": prep,
                        "status": str(cls_info["status"]),
                        "reason": str(cls_info["reason"]),
                        "needs_norm": False,
                        "candidates": [],
                        "draft_word": prep,
                    }
                )
            else:
                cands = self.lexicon.generate_candidates(prep, max_candidates=6)
                draft_best = cands[0].word if cands else prep
                draft_items.append(
                    {
                        "index": idx,
                        "original": tok,
                        "preprocessed": prep,
                        "status": str(cls_info["status"]),
                        "reason": str(cls_info["reason"]),
                        "needs_norm": True,
                        "candidates": cands,
                        "draft_word": draft_best,
                    }
                )

        # Stage 3 & 4: Evaluate each non-baku token using FLAIR Bidirectional Context
        # Run up to 2 passes so multi-slang neighbor context (e.g., "mkn hari mkn macet") converges cleanly!
        resolved_words: List[str] = [item["draft_word"] for item in draft_items]
        norm_indices = [item["index"] for item in draft_items if item["needs_norm"]]
        num_passes = 2 if len(norm_indices) > 1 else 1
        token_outputs: List[Dict[str, Any]] = []

        for pass_num in range(num_passes):
            token_outputs = []
            for idx, item in enumerate(draft_items):
                if not item["needs_norm"]:
                    norm_word = item.get("forced_normalized", item["draft_word"])
                    resolved_words[idx] = norm_word
                    if pass_num == num_passes - 1:
                        token_outputs.append(
                            {
                                "index": idx,
                                "original": item["original"],
                                "preprocessed": item["preprocessed"],
                                "normalized": norm_word,
                                "status": item["status"],
                                "reason": item["reason"],
                                "changed": norm_word.lower() != item["original"].lower(),
                                "consonant_skeleton": consonant_skeleton(item["preprocessed"])
                                if re.search(r"[a-zA-Z]", item["preprocessed"])
                                else "",
                                "left_context": " ".join(
                                    t for t in resolved_words[max(0, idx - 6) : idx] if re.search(r"[a-zA-Z0-9]", t)
                                ),
                                "right_context": " ".join(
                                    t for t in resolved_words[idx + 1 : idx + 7] if re.search(r"[a-zA-Z0-9]", t)
                                ),
                                "candidates": [],
                            }
                        )
                    continue

                left_ctx_tokens = [
                    t for t in resolved_words[max(0, idx - 6) : idx] if re.search(r"[a-zA-Z0-9]", t)
                ]
                right_ctx_tokens = [
                    t for t in resolved_words[idx + 1 : idx + 7] if re.search(r"[a-zA-Z0-9]", t)
                ]

                cands = item["candidates"]
                cand_words = [c.word for c in cands]

                fwd_lps, bwd_lps = self._score_candidates_bidirectional(
                    left_ctx_tokens, right_ctx_tokens, cand_words
                )
                fwd_probs = _softmax_list(fwd_lps)
                bwd_probs = _softmax_list(bwd_lps)

                scored_cands: List[Dict[str, Any]] = []
                for c_idx, c in enumerate(cands):
                    p_fwd = fwd_probs[c_idx]
                    p_bwd = bwd_probs[c_idx]
                    s_flair = 0.5 * p_fwd + 0.5 * p_bwd
                    s_spell = c.spelling_metrics["spelling_score"]
                    s_lex = c.lexicon_prior
                    final_score = (
                        WEIGHT_FLAIR * s_flair
                        + WEIGHT_SPELLING * s_spell
                        + WEIGHT_LEXICON * s_lex
                    )
                    scored_cands.append(
                        {
                            "word": c.word,
                            "source": c.source,
                            "in_kbbi": c.in_kbbi,
                            "edit_distance": c.spelling_metrics["edit_distance"],
                            "max_len": c.spelling_metrics["max_len"],
                            "lev_sim": c.spelling_metrics["lev_sim"],
                            "subseq_ratio": c.spelling_metrics["subseq_ratio"],
                            "skeleton_match": c.spelling_metrics["skeleton_match"],
                            "first_char_match": c.spelling_metrics["first_char_match"],
                            "spelling_score": round(s_spell, 4),
                            "lexicon_prior": round(s_lex, 4),
                            "forward_log_prob": round(fwd_lps[c_idx], 4),
                            "backward_log_prob": round(bwd_lps[c_idx], 4),
                            "forward_prob": round(p_fwd, 4),
                            "backward_prob": round(p_bwd, 4),
                            "flair_score": round(s_flair, 4),
                            "final_score": round(final_score, 4),
                            "confidence_pct": 0.0,
                            "is_winner": False,
                        }
                    )

                # Rank and mark winner
                total_final = sum(sc["final_score"] for sc in scored_cands) or 1.0
                best_idx = max(range(len(scored_cands)), key=lambda i: scored_cands[i]["final_score"])
                for i, sc in enumerate(scored_cands):
                    sc["confidence_pct"] = round((sc["final_score"] / total_final) * 100.0, 2)
                    sc["is_winner"] = i == best_idx

                scored_cands.sort(key=lambda x: -x["final_score"])
                winner_word = scored_cands[0]["word"] if scored_cands else item["preprocessed"]
                resolved_words[idx] = winner_word

                if pass_num == num_passes - 1:
                    token_outputs.append(
                        {
                            "index": idx,
                            "original": item["original"],
                            "preprocessed": item["preprocessed"],
                            "normalized": winner_word,
                            "status": item["status"],
                            "reason": item["reason"],
                            "changed": winner_word.lower() != item["original"].lower(),
                            "consonant_skeleton": consonant_skeleton(item["preprocessed"]),
                            "left_context": " ".join(left_ctx_tokens),
                            "right_context": " ".join(right_ctx_tokens),
                            "candidates": scored_cands,
                        }
                    )

        # Stage 5: Sentence reconstruction (join clitic 'nya' and attach punctuation cleanly)
        normalized_text = self._reconstruct_sentence(token_outputs)
        preprocessed_text = " ".join(t["preprocessed"] for t in token_outputs)

        baku_count = sum(1 for t in token_outputs if t["status"] == "baku_kbbi")
        normalized_count = sum(1 for t in token_outputs if t["changed"])
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        return {
            "input_text": text,
            "preprocessed_text": preprocessed_text,
            "normalized_text": normalized_text,
            "elapsed_ms": elapsed_ms,
            "flair_mode": self.flair_mode,
            "weights": {
                "flair": WEIGHT_FLAIR,
                "spelling": WEIGHT_SPELLING,
                "lexicon": WEIGHT_LEXICON,
            },
            "stats": {
                "total_tokens": len(token_outputs),
                "baku_count": baku_count,
                "normalized_count": normalized_count,
            },
            "tokens": token_outputs,
        }

    @staticmethod
    def _reconstruct_sentence(tokens: List[Dict[str, Any]]) -> str:
        parts: List[str] = []
        no_space_before = {".", ",", "!", "?", ":", ";", ")", "]", "}"}
        no_space_after = {"(", "[", "{"}

        for i, tok in enumerate(tokens):
            word = tok["normalized"]
            if not parts:
                parts.append(word)
                continue

            prev = parts[-1]
            # Attach Indonesian clitic 'nya' if separated by whitespace after a word
            if word == "nya" and re.search(r"[a-zA-Z]$", prev):
                parts[-1] = prev + "nya"
                continue

            if word in no_space_before or prev in no_space_after:
                parts[-1] = prev + word
            else:
                parts.append(word)

        return " ".join(parts)

