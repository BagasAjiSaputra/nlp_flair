"""
Manajer Kamus KBBI V, Leksikon Gaul/IndoCollex, dan Indeks Pola Konsonan.

Tugas modul ini:
1. Membaca kamus KBBI V, daftar baku-tidak baku, Kamus Alay, IndoCollex, dan slang_rules.json.
2. Mengecek apakah suatu kata sudah baku di KBBI (termasuk kata berimbuhan/klitika).
3. Membangkitkan daftar kandidat kata baku KBBI beserta skor kemiripan huruf (S_ejaan).
"""

from __future__ import annotations

import csv
import json
import pickle
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

VOWELS = set("aeiou")


def consonant_skeleton(word: str) -> str:
    """Ambil urutan huruf konsonan saja (contoh: 'kemarin' -> 'kmrn')."""
    clean = re.sub(r"[^a-z]", "", word.lower())
    return "".join(ch for ch in clean if ch not in VOWELS) or clean


def collapsed_skeleton(word: str) -> str:
    """Ambil konsonan tanpa pengulangan berurutan (contoh: 'cantik'/'cnttik' -> 'cntk')."""
    skel = consonant_skeleton(word)
    if not skel:
        return ""
    out = [skel[0]]
    for ch in skel[1:]:
        if ch != out[-1]:
            out.append(ch)
    return "".join(out)


def levenshtein_distance(a: str, b: str) -> int:
    """Hitung jarak edit Levenshtein (jumlah sisip/hapus/ganti huruf) dengan Dynamic Programming."""
    if a == b:
        return 0
    if not a or not b:
        return len(a) + len(b)
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        curr = [i]
        for j, cb in enumerate(b, start=1):
            curr.append(min(curr[j - 1] + 1, prev[j] + 1, prev[j - 1] + (ca != cb)))
        prev = curr
    return prev[-1]


def subsequence_match_ratio(query: str, target: str) -> float:
    """Proporsi huruf pada query yang muncul berurutan di target (0.0 .. 1.0)."""
    q = re.sub(r"[^a-z]", "", query.lower())
    t = re.sub(r"[^a-z]", "", target.lower())
    if not q or not t:
        return 0.0
    qi = 0
    for ch in t:
        if qi < len(q) and ch == q[qi]:
            qi += 1
    return qi / len(q)


def compute_spelling_metrics(slang: str, candidate: str) -> Dict[str, float]:
    """Hitung seluruh komponen Skor Pola Huruf (S_ejaan) agar identik dengan simulasi Excel."""
    s = slang.lower().strip()
    c_main = candidate.lower().strip().replace(" ", "")
    ed = levenshtein_distance(s, c_main)
    max_len = max(len(s), len(c_main), 1)
    lev_sim = max(0.0, 1.0 - (ed / max_len))
    subseq = subsequence_match_ratio(s, c_main)

    skel_s, skel_c = consonant_skeleton(s), consonant_skeleton(c_main)
    if skel_s and skel_s == skel_c:
        skel_match = 1.0
    elif skel_s and subsequence_match_ratio(skel_s, skel_c) == 1.0:
        skel_match = 0.7
    else:
        skel_match = 0.0

    first_char = 1.0 if (s and c_main and s[0] == c_main[0]) else 0.0
    spelling_score = 0.45 * lev_sim + 0.30 * subseq + 0.15 * skel_match + 0.10 * first_char

    return {
        "edit_distance": ed,
        "max_len": max_len,
        "lev_sim": round(lev_sim, 4),
        "subseq_ratio": round(subseq, 4),
        "skeleton_match": round(skel_match, 4),
        "first_char_match": round(first_char, 4),
        "spelling_score": round(spelling_score, 4),
    }


@dataclass
class CandidateItem:
    word: str
    source: str
    in_kbbi: bool
    lexicon_prior: float
    spelling_metrics: Dict[str, float]


class LexiconManager:
    """Pengelola kamus KBBI V, leksikon singkatan sosial media, dan indeks konsonan."""

    def __init__(self, data_dir: str | Path):
        self.data_dir = Path(data_dir)
        self.cache_path = self.data_dir / "lexicon_cache.pkl"

        # Muat aturan singkatan/cakapan dari data/slang_rules.json
        rules = json.loads((self.data_dir / "slang_rules.json").read_text(encoding="utf-8"))
        self.cakapan_map: Dict[str, List[str]] = rules["cakapan_canonical_map"]
        self.ambiguous_slang: Set[str] = set(rules["ambiguous_kbbi_slang"])
        self.equal_ambig_keys: Set[str] = set(rules["equal_ambiguous_keys"])
        self.safe_formal: Set[str] = set(rules["safe_formal_exact"])
        self.colloquial_bridge: Dict[str, List[str]] = rules["colloquial_to_formal_bridge"]

        self.kbbi_formal: Set[str] = set()
        self.kbbi_cakapan: Set[str] = set()
        self.kbbi_redirect: Dict[str, str] = {}
        self.baku_tidak_baku: Dict[str, str] = {}
        self.slang_counts: Dict[str, Counter] = defaultdict(Counter)
        self.skeleton_index: Dict[str, List[str]] = defaultdict(list)
        self.collapsed_skel_index: Dict[str, List[str]] = defaultdict(list)
        self.word_freq_hint: Counter = Counter()

        self._load_or_build()

    def _load_or_build(self) -> None:
        if self.cache_path.exists():
            try:
                with open(self.cache_path, "rb") as f:
                    data = pickle.load(f)
                for key, val in data.items():
                    setattr(self, key, val)
                return
            except Exception:
                pass

        self._build_from_sources()
        try:
            cache_keys = [
                "kbbi_formal", "kbbi_cakapan", "kbbi_redirect", "baku_tidak_baku",
                "slang_counts", "skeleton_index", "collapsed_skel_index", "word_freq_hint",
            ]
            with open(self.cache_path, "wb") as f:
                pickle.dump({k: getattr(self, k) for k in cache_keys}, f, protocol=pickle.HIGHEST_PROTOCOL)
        except Exception:
            pass

    def _add_canonical_count(self, slang: str, formal: str, weight: int) -> None:
        """Catat pasangan slang -> baku sambil mengarahkan ragam cakapan ke bentuk formal KBBI."""
        targets = self.cakapan_map.get(formal, [formal])
        for idx, tgt in enumerate(targets):
            w = weight if idx == 0 else max(1, weight // 2)
            self.slang_counts[slang][tgt] += w
            self.word_freq_hint[tgt] += max(1, w // 2)

    def _load_slang_table(self, filename: str, slang_col: str, formal_col: str, weight: int, delimiter: str = ",") -> None:
        """Helper seragam untuk membaca dataset kamus slang (CSV/TSV)."""
        path = self.data_dir / filename
        if not path.exists():
            return
        with open(path, encoding="utf-8") as f:
            for r in csv.DictReader(f, delimiter=delimiter):
                sl = (r.get(slang_col) or "").strip().lower()
                fm = (r.get(formal_col) or "").strip().lower()
                if sl and fm and sl != fm:
                    self._add_canonical_count(sl, fm, weight)

    def _build_from_sources(self) -> None:
        # 1. Baca KBBI V (kata baku, ragam cakapan, turunan, dan rujukan '->' tidak baku)
        kbbi_path = self.data_dir / "kbbi_v.csv"
        if kbbi_path.exists():
            raw_redirects: Dict[str, str] = {}
            with open(kbbi_path, encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    key_w = re.sub(r"\s*\(\d+\)\s*", "", (r.get("key") or "").strip().lower())
                    sub = (r.get("submakna") or "").strip()
                    if sub.startswith("→") and re.fullmatch(r"[a-z]+", key_w):
                        tgt = re.sub(r"\s*\(\d+\)\s*", "", sub.lstrip("→ ").strip().lower())
                        if re.fullmatch(r"[a-z]+", tgt):
                            raw_redirects[key_w] = tgt
                        continue

                    is_cak = "cakapan" in (r.get("kelas") or "").lower()
                    nama_w = re.sub(r"\s*\(\d+\)\s*", "", (r.get("nama") or "").strip().lower()).replace(".", "")
                    for w in (key_w, nama_w):
                        if w and re.fullmatch(r"[a-z]+(?:-[a-z]+)?", w):
                            (self.kbbi_cakapan if is_cak else self.kbbi_formal).add(w)

                    for col in ("kata_dasar", "kata_turunan", "gabungan_kata"):
                        for part in re.split(r"[;,]+", (r.get(col) or "").strip().lower()):
                            w = re.sub(r"\s*\(\d+\)\s*", "", part).strip()
                            if w and re.fullmatch(r"[a-z]+(?:-[a-z]+)?", w):
                                self.kbbi_formal.add(w)

            self.kbbi_redirect = {k: v for k, v in raw_redirects.items() if k not in self.kbbi_formal}

        self.kbbi_formal.update(self.safe_formal)
        self.kbbi_formal.add("semakin")
        self.kbbi_redirect.pop("semakin", None)

        # 2. Baca daftar ejaan salah -> benar (resiko -> risiko, apotik -> apotek)
        btb_path = self.data_dir / "daftar_baku_tidak_baku.csv"
        if btb_path.exists():
            with open(btb_path, encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    s, b = (r.get("SALAH") or "").strip().lower(), (r.get("BENAR") or "").strip().lower()
                    if s and b and " " not in s and s != b:
                        self.baku_tidak_baku[s] = b
                        self.slang_counts[s][b] += 15
                        self.kbbi_formal.add(b)
                        if s not in self.safe_formal:
                            self.kbbi_formal.discard(s)

        # 3. Baca dataset slang publik (Kamus Alay & IndoCollex)
        self._load_slang_table("colloquial-indonesian-lexicon.csv", "slang", "formal", weight=2)
        self._load_slang_table("informal_formal_dict.tsv", "informal", "formal", weight=10, delimiter="\t")
        self._load_slang_table("indocollex_full.csv", "transformed", "original-for", weight=10)

        # 4. Gabungkan bridge singkatan media sosial & seimbangkan kata ambigu (mkn, bls, bkn)
        for sl, targets in self.colloquial_bridge.items():
            if sl in self.equal_ambig_keys:
                base_w = max(20, max(self.slang_counts[sl].values(), default=20))
                for idx, tgt in enumerate(targets):
                    self.slang_counts[sl][tgt] = base_w if idx < 2 else max(10, base_w // 2)
                    self.word_freq_hint[tgt] += 10
            else:
                for idx, tgt in enumerate(targets):
                    self.slang_counts[sl][tgt] += 25 if idx == 0 else 15
                    self.word_freq_hint[tgt] += 10

        # Beri bobot frekuensi dasar ke kata fungsi umum Bahasa Indonesia agar unggul di skeleton_index
        for common_w in ("oleh", "selalu", "maha", "esa", "akan", "untuk", "atau", "dengan", "karena", "semua", "tetapi"):
            self.word_freq_hint[common_w] += 50

        # 5. Bangun inverted index kerangka konsonan untuk pencarian O(1) di 71rb+ kata KBBI
        for w in sorted(self.kbbi_formal):
            if "-" in w or len(w) < 2:
                continue
            sk, csk = consonant_skeleton(w), collapsed_skeleton(w)
            self.skeleton_index[sk].append(w)
            if csk != sk:
                self.collapsed_skel_index[csk].append(w)

        for index_map in (self.skeleton_index, self.collapsed_skel_index):
            for key in index_map:
                index_map[key].sort(key=lambda x: (-self.word_freq_hint.get(x, 0), len(x), x))

    def is_kbbi_affixed_valid(self, word: str) -> Tuple[bool, Optional[str]]:
        """Cek kata baku KBBI termasuk kata ulang dan kata berimbuhan/klitika (-ku, -mu, -nya, di-, ber-, dll)."""
        w = word.lower()
        if w in self.kbbi_formal:
            return True, w
        if "-" in w:
            parts = w.split("-")
            if len(parts) == 2 and all(parts) and all(self.is_kbbi_affixed_valid(p)[0] for p in parts):
                return True, w
        for suf in ("ku", "mu", "nya", "lah", "kah", "pun"):
            if w.endswith(suf) and len(w) > len(suf) + 2 and w[: -len(suf)] in self.kbbi_formal:
                return True, w[: -len(suf)]
        for pref in ("di", "ke", "se", "ter", "ber"):
            if w.startswith(pref) and len(w) > len(pref) + 2:
                stem = w[len(pref) :]
                if stem in self.kbbi_formal:
                    return True, stem
                for suf in ("ku", "mu", "nya", "kan", "i", "an"):
                    if stem.endswith(suf) and len(stem) > len(suf) + 2 and stem[: -len(suf)] in self.kbbi_formal:
                        return True, stem[: -len(suf)]
        return False, None

    def classify_token(self, token: str) -> Dict[str, object]:
        """Klasifikasikan token: baku KBBI vs singkatan/ejaan tidak baku/OOV."""
        w = token.lower()
        if not re.fullmatch(r"[a-z]+(?:-[a-z]+)?", w):
            return {"status": "non_word", "needs_normalization": False, "reason": "Tanda baca / angka"}
        if w in self.baku_tidak_baku:
            return {"status": "tidak_baku_ejaan", "needs_normalization": True, "reason": f"Ejaan tidak baku (KBBI -> {self.baku_tidak_baku[w]})"}
        if w in self.kbbi_redirect and w not in self.safe_formal:
            return {"status": "tidak_baku_ejaan", "needs_normalization": True, "reason": f"Bentuk tidak baku KBBI (-> {self.kbbi_redirect[w]})"}
        if (w in self.ambiguous_slang or w in self.colloquial_bridge) and w not in self.safe_formal:
            return {"status": "singkatan_gaul", "needs_normalization": True, "reason": "Singkatan / kata tidak baku media sosial"}

        valid, base = self.is_kbbi_affixed_valid(w)
        if valid:
            return {"status": "baku_kbbi", "needs_normalization": False, "reason": f"Kata baku KBBI ({base})"}
        if w in self.kbbi_cakapan:
            return {"status": "ragam_cakapan", "needs_normalization": True, "reason": "Ragam cakapan (perlu pembakuan KBBI)"}
        return {"status": "oov_tidak_baku", "needs_normalization": True, "reason": "Tidak ditemukan di KBBI V (OOV)"}

    def generate_candidates(self, token: str, max_candidates: int = 6) -> List[CandidateItem]:
        """Bangkitkan kandidat kata baku dari Redirect KBBI, Leksikon Kolokial, Pola Konsonan, dan Levenshtein."""
        w = token.lower()
        cand_sources: Dict[str, Tuple[str, float]] = {}

        def add_cand(word: str, source: str, prior: float) -> None:
            word = word.strip().lower()
            if not word or word == w:
                return
            if word in cand_sources:
                old_src, old_prior = cand_sources[word]
                cand_sources[word] = (old_src if source in old_src else f"{old_src} + {source}", max(old_prior, prior))
            else:
                cand_sources[word] = (source, prior)

        if w in self.baku_tidak_baku:
            add_cand(self.baku_tidak_baku[w], "KBBI Tidak Baku", 1.0)
        if w in self.kbbi_redirect:
            add_cand(self.kbbi_redirect[w], "KBBI V Redirect", 1.0)

        if w in self.slang_counts:
            top_items = self.slang_counts[w].most_common(6)
            max_cnt = top_items[0][1] if top_items else 1
            for fm, cnt in top_items:
                if cnt < 0.05 * max_cnt and fm not in self.colloquial_bridge.get(w, []):
                    continue
                add_cand(fm, "Leksikon Kolokial", min(1.0, 0.25 + 0.75 * (cnt / max_cnt)))

        # Pencocokan pola konsonan di KBBI (prioritaskan huruf awal sama untuk vokal maupun konsonan)
        for index_map, skel in ((self.skeleton_index, consonant_skeleton(w)), (self.collapsed_skel_index, collapsed_skeleton(w))):
            hits = index_map.get(skel, [])
            if w:
                same_start = [h for h in hits if h.startswith(w[0])]
                hits = same_start if (w[0] not in VOWELS and same_start) else (same_start + [h for h in hits if not h.startswith(w[0])])
            for hit in hits[:8]:
                add_cand(hit, "Pola Konsonan KBBI", 0.15 if hit in self.word_freq_hint else 0.10)
            if len(cand_sources) >= max_candidates:
                break

        # Pencocokan pola konsonan kata berimbuhan (contoh: 'dibrkti' -> 'di' + 'berkat' + 'i' = 'diberkati')
        if len(cand_sources) < 4 and len(w) >= 5:
            for pref in ("di", "me", "ber", "ter", "ke", "se", "pe"):
                if not w.startswith(pref):
                    continue
                body = w[len(pref) :]
                for suf in ("i", "kan", "an", "nya", ""):
                    if suf and not body.endswith(suf):
                        continue
                    stem = body[: -len(suf)] if suf else body
                    if len(stem) < 3:
                        continue
                    for root in self.skeleton_index.get(consonant_skeleton(stem), [])[:4]:
                        if root.startswith(stem[0]):
                            add_cand(f"{pref}{root}{suf}", "Imbuhan + Pola Konsonan KBBI", 0.25)

        # Pencarian jarak edit fallback jika kandidat masih < 4
        if len(cand_sources) < 4 and len(w) >= 2:
            fallback = []
            for kw in self.kbbi_formal:
                if "-" in kw or not (max(2, len(w) - 1) <= len(kw) <= min(len(w) + 5, 14)):
                    continue
                if len(w) > 3 and kw[0] != w[0]:
                    continue
                if subsequence_match_ratio(w, kw) >= 0.75 or levenshtein_distance(w, kw) <= 2:
                    m = compute_spelling_metrics(w, kw)
                    fallback.append((m["spelling_score"] + (0.12 if kw in self.word_freq_hint else 0.0), kw))
            for _, kw in sorted(fallback, reverse=True)[:6]:
                add_cand(kw, "Kemiripan Ejaan KBBI", 0.15)

        # Jika OOV bukan singkatan kamus (bisa jadi nama orang/merek, mis. 'prbwo'/'prabowo'), izinkan opsi asli
        is_known_slang = w in self.slang_counts or w in self.baku_tidak_baku or w in self.kbbi_redirect or w in self.ambiguous_slang or w in self.colloquial_bridge
        if not cand_sources:
            cand_sources[w] = ("Asli (Tidak Berubah)", 0.1)
        elif not is_known_slang and len(w) >= 4 and any(ch in VOWELS for ch in w):
            cand_sources[w] = ("Asli (Kemungkinan Nama/Istilah)", 0.35)

        items: List[CandidateItem] = []
        for cand_word, (src, prior) in cand_sources.items():
            in_kbbi = all((p in self.kbbi_formal) or self.is_kbbi_affixed_valid(p)[0] for p in cand_word.split())
            items.append(
                CandidateItem(
                    word=cand_word,
                    source=src,
                    in_kbbi=in_kbbi,
                    lexicon_prior=round(prior if in_kbbi else max(0.05, prior - 0.25), 4),
                    spelling_metrics=compute_spelling_metrics(w, cand_word),
                )
            )

        # Jaga kandidat Leksikon/KBBI agar tidak tergeser kebetulan pola konsonan sebelum FLAIR menilai
        lex_items = [x for x in items if any(tag in x.source for tag in ("Leksikon", "KBBI Tidak Baku", "KBBI V Redirect"))]
        other_items = [x for x in items if x not in lex_items]
        lex_items.sort(key=lambda x: (-(0.70 * x.lexicon_prior + 0.20 * x.spelling_metrics["spelling_score"] + (0.10 if x.in_kbbi else 0.0)), x.word))
        other_items.sort(key=lambda x: (-(0.45 * x.lexicon_prior + 0.45 * x.spelling_metrics["spelling_score"] + (0.10 if x.in_kbbi else 0.0)), x.word))
        return (lex_items + other_items)[:max_candidates]

    def stats(self) -> Dict[str, int]:
        return {
            "kbbi_formal_words": len(self.kbbi_formal),
            "kbbi_cakapan_words": len(self.kbbi_cakapan),
            "kbbi_redirects": len(self.kbbi_redirect),
            "slang_lexicon_keys": len(self.slang_counts),
            "skeleton_buckets": len(self.skeleton_index),
        }
