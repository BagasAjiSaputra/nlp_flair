"""
KBBI V & Indonesian Colloquial Lexicon Manager.

Builds unified lookup tables and a consonant-skeleton index from public datasets:
- kbbi_v.csv (KBBI V formal words, colloquial/cakapan flags, and non-standard redirects)
- daftar_baku_tidak_baku.csv (standard vs non-standard word pairs)
- colloquial-indonesian-lexicon.csv (social media slang & contexts)
- informal_formal_dict.tsv & indocollex_full.csv (IndoCollex)
"""

from __future__ import annotations

import csv
import os
import pickle
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

VOWELS = set("aeiou")

# Shared canonical mapping from colloquial/cakapan words to formal KBBI equivalents
CAKAPAN_CANONICAL_MAP: Dict[str, Tuple[str, ...]] = {
    "enggak": ("tidak",),
    "nggak": ("tidak",),
    "ngga": ("tidak",),
    "kalo": ("kalau",),
    "udah": ("sudah",),
    "aja": ("saja",),
    "gimana": ("bagaimana",),
    "gitu": ("begitu",),
    "kayak": ("seperti",),
    "tapi": ("tetapi",),
    "banget": ("sekali", "sangat"),
}


def add_canonical_lexicon_count(
    slang_counts: Dict[str, Counter],
    word_freq_hint: Counter,
    slang: str,
    formal: str,
    weight: int,
) -> None:
    """Record a slang->formal mapping while promoting cakapan words to formal KBBI equivalents."""
    targets = CAKAPAN_CANONICAL_MAP.get(formal, (formal,))
    for idx, tgt in enumerate(targets):
        w = weight if idx == 0 else max(1, weight // 2)
        slang_counts[slang][tgt] += w
        word_freq_hint[tgt] += max(1, w // 2)


# Words that are valid in KBBI (or short letters) yet frequently act as slang abbreviations
# in Indonesian social media comments (so they should be evaluated via context).
AMBIGUOUS_KBBI_SLANG: Set[str] = {
    "lg",
    "sm",
    "tp",
    "sy",
    "km",
    "pd",
    "dlm",
    "dgn",
    "utk",
    "krn",
    "blm",
    "bgt",
    "skrg",
    "kmrn",
    "yg",
    "gak",
    "ga",
    "gk",
    "tdk",
    "bkn",
    "jgn",
    "jg",
    "jd",
    "br",
    "bls",
    "mkn",
    "gpp",
    "otw",
    "org",
    "bs",
    "bisa",  # keep normal word 'bisa' as baku, 'bs' is slang
    "dr",
    "dri",
    "k",
    "d",
    "y",
    "q",
    "th",
    "thn",
    "hr",
    "bln",
    "kl",
    "klo",
    "klw",
    "sdh",
    "udh",
    "dah",
    "aja",
    "aj",
    "kok",
    "nih",
    "sih",
    "tuh",
    "deh",
    "dong",
    "donk",
    "kuy",
    "btw",
    "fyi",
    "wkwk",
    "haha",
    "bgs",
    "mhl",
    "mrh",
    "cpt",
    "lmbat",
    "tmn",
    "tmpt",
    "kmpus",
    "rmh",
    "jln",
    "bli",
    "bju",
    "slmt",
    "smga",
    "trus",
    "trs",
    "cntik",
    "mrip",
    "dpke",
    "pke",
    "pk",
    "hdup",
    "hdp",
    "kedpan",
    "kdpn",
    "mndpt",
    "bnyk",
    "byk",
    "dpt",
    "msih",
    "msh",
    "skit",
    "sht",
    "mksd",
    "mksh",
    "tq",
    "thx",
}
# Ensure actual standard words like 'bisa', 'kok' aren't wrongly forced into slang unless needed
AMBIGUOUS_KBBI_SLANG.discard("bisa")
AMBIGUOUS_KBBI_SLANG.discard("kok")

# Canonical colloquial-to-formal KBBI enrichment (bridges ragam cakapan / social acronyms to KBBI baku)
COLLOQUIAL_TO_FORMAL_BRIDGE: Dict[str, List[str]] = {
    "gak": ["tidak", "enggak"],
    "ga": ["tidak"],
    "gk": ["tidak"],
    "nggak": ["tidak"],
    "ngga": ["tidak"],
    "enggak": ["tidak"],
    "tdk": ["tidak"],
    "gpp": ["tidak apa-apa"],
    "gapapa": ["tidak apa-apa"],
    "otw": ["dalam perjalanan", "sedang menuju"],
    "bgt": ["sekali", "sangat"],
    "banget": ["sekali", "sangat"],
    "yg": ["yang"],
    "sy": ["saya"],
    "gw": ["saya", "aku"],
    "gue": ["saya", "aku"],
    "gua": ["saya", "aku"],
    "lo": ["kamu", "anda"],
    "lu": ["kamu", "anda"],
    "km": ["kamu", "kami"],
    "kmu": ["kamu"],
    "blm": ["belum"],
    "blom": ["belum"],
    "kmrn": ["kemarin"],
    "kmarim": ["kemarin"],
    "mkn": ["makan", "makin", "makna"],
    "bls": ["balas", "belas", "bilas"],
    "br": ["baru", "bir"],
    "bkn": ["bukan", "bikin"],
    "bikin": ["membuat", "bikin"],
    "lg": ["lagi", "lagu"],
    "lgi": ["lagi"],
    "sm": ["sama", "semua"],
    "sma": ["sama", "semua"],
    "tp": ["tetapi", "tapi"],
    "tpi": ["tetapi", "tapi"],
    "tapi": ["tetapi", "tapi"],
    "dgn": ["dengan"],
    "dg": ["dengan"],
    "utk": ["untuk"],
    "u/": ["untuk"],
    "krn": ["karena"],
    "karna": ["karena"],
    "krena": ["karena"],
    "kl": ["kalau"],
    "klo": ["kalau"],
    "klw": ["kalau"],
    "kalo": ["kalau"],
    "jgn": ["jangan"],
    "jg": ["juga"],
    "jga": ["juga"],
    "jd": ["jadi"],
    "jdi": ["jadi"],
    "skrg": ["sekarang"],
    "skg": ["sekarang"],
    "sdh": ["sudah"],
    "udh": ["sudah"],
    "udah": ["sudah"],
    "dh": ["sudah", "deh"],
    "aja": ["saja"],
    "aj": ["saja"],
    "ae": ["saja"],
    "doang": ["saja"],
    "dr": ["dari", "dokter"],
    "dri": ["dari"],
    "pd": ["pada", "percaya diri"],
    "dlm": ["dalam"],
    "k": ["ke", "kak"],
    "d": ["di", "ada"],
    "di": ["di"],
    "th": ["tahun", "teh", "tahu"],
    "thn": ["tahun"],
    "hr": ["hari"],
    "bln": ["bulan"],
    "org": ["orang"],
    "orng": ["orang"],
    "tmn": ["teman"],
    "temen": ["teman"],
    "bgs": ["bagus"],
    "mhl": ["mahal"],
    "mrh": ["murah", "marah"],
    "cpt": ["cepat"],
    "cepet": ["cepat"],
    "bs": ["bisa", "besok"],
    "bsk": ["besok"],
    "pg": ["pagi"],
    "mlm": ["malam"],
    "sore": ["sore"],
    "siang": ["siang"],
    "rmh": ["rumah"],
    "jln": ["jalan"],
    "kmpus": ["kampus"],
    "bli": ["beli"],
    "bju": ["baju"],
    "pke": ["pakai"],
    "dpke": ["dipakai"],
    "liat": ["lihat"],
    "diliat": ["dilihat"],
    "trs": ["terus"],
    "trus": ["terus"],
    "sampe": ["sampai"],
    "ampe": ["sampai"],
    "gimana": ["bagaimana"],
    "gmn": ["bagaimana"],
    "gitu": ["begitu"],
    "gt": ["begitu"],
    "gtu": ["begitu"],
    "kayak": ["seperti"],
    "kyk": ["seperti"],
    "ky": ["seperti"],
    "emg": ["memang"],
    "emang": ["memang"],
    "bener": ["benar"],
    "bnr": ["benar"],
    "byk": ["banyak"],
    "bnyk": ["banyak"],
    "dpt": ["dapat"],
    "msh": ["masih"],
    "msih": ["masih"],
    "mksh": ["terima kasih"],
    "makasih": ["terima kasih"],
    "trmksh": ["terima kasih"],
    "slmt": ["selamat"],
    "smga": ["semoga"],
    "smoga": ["semoga"],
    "cntik": ["cantik"],
    "mrip": ["mirip"],
    "hdup": ["hidup"],
    "hdp": ["hidup"],
    "kedpan": ["ke depan", "kedepan"],
    "kdpn": ["ke depan"],
    "ngapain": ["mengapa", "sedang apa"],
    "tau": ["tahu"],
    "tw": ["tahu"],
    "kpn": ["kapan"],
    "dmn": ["di mana", "dimana"],
    "kmn": ["ke mana", "kemana"],
    "knp": ["kenapa", "mengapa"],
    "knapa": ["kenapa", "mengapa"],
    "bbrp": ["beberapa"],
    "tsb": ["tersebut"],
    "dll": ["dan lain-lain"],
    "dsb": ["dan sebagainya"],
    "spt": ["seperti"],
    "sptnya": ["sepertinya"],
    "sepertix": ["sepertinya"],
    "nya": ["nya"],
    "nih": ["ini"],
    "tu": ["itu"],
    "ni": ["ini"],
    "btw": ["omong-omong"],
}

# Common informal-looking words that are valid formal words and should NOT be mutated
SAFE_FORMAL_EXACT: Set[str] = {
    "di",
    "ke",
    "dari",
    "yang",
    "dan",
    "atau",
    "ini",
    "itu",
    "saya",
    "aku",
    "kamu",
    "kami",
    "kita",
    "mereka",
    "dia",
    "anda",
    "belum",
    "sudah",
    "akan",
    "sedang",
    "tidak",
    "bukan",
    "pada",
    "dalam",
    "untuk",
    "dengan",
    "karena",
    "tetapi",
    "kalau",
    "jika",
    "bila",
    "saat",
    "hari",
    "malam",
    "pagi",
    "siang",
    "sore",
    "kemarin",
    "besok",
    "sekarang",
    "makan",
    "minum",
    "tidur",
    "jalan",
    "rumah",
    "pasar",
    "kampus",
    "kerja",
    "beli",
    "baju",
    "baru",
    "lama",
    "bagus",
    "baik",
    "mahal",
    "murah",
    "sehat",
    "penting",
    "suka",
    "cinta",
    "teman",
    "pesan",
    "balas",
    "lihat",
    "benar",
    "sekali",
    "sangat",
    "makin",
    "semakin",
    "lagi",
    "sama",
    "juga",
    "jadi",
    "jangan",
    "apa",
    "siapa",
    "mana",
    "kapan",
    "mengapa",
    "bagaimana",
    "berapa",
    "banyak",
    "semua",
    "ada",
    "bisa",
    "dapat",
    "masih",
    "harus",
    "mau",
    "ingin",
    "boleh",
    "orang",
    "tahun",
    "bulan",
    "minggu",
    "selamat",
    "semoga",
    "terima",
    "kasih",
    "maaf",
    "tolong",
    "mohon",
    "halo",
    "hai",
    "harga",
    "harganya",
    "macet",
    "ramai",
    "rame",  # handled if needed
    "kok",
    "nya",
}
SAFE_FORMAL_EXACT.discard("rame")  # 'rame' -> 'ramai'


def consonant_skeleton(word: str) -> str:
    """Extract consonant sequence from a lowercase alphabetic word."""
    clean = re.sub(r"[^a-z]", "", word.lower())
    skel = "".join(ch for ch in clean if ch not in VOWELS)
    return skel or clean


def collapsed_skeleton(word: str) -> str:
    """Extract deduplicated consecutive consonants (handles 'cantik'/'cntik' vs 'cnttik')."""
    skel = consonant_skeleton(word)
    if not skel:
        return ""
    out = [skel[0]]
    for ch in skel[1:]:
        if ch != out[-1]:
            out.append(ch)
    return "".join(out)


def levenshtein_distance(a: str, b: str) -> int:
    """Compute Levenshtein edit distance between two strings."""
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        curr = [i]
        for j, cb in enumerate(b, start=1):
            ins = curr[j - 1] + 1
            dele = prev[j] + 1
            sub = prev[j - 1] + (0 if ca == cb else 1)
            curr.append(min(ins, dele, sub))
        prev = curr
    return prev[-1]


def subsequence_match_ratio(query: str, target: str) -> float:
    """Proportion of query characters matched in order inside target."""
    if not query or not target:
        return 0.0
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
    """
    Compute transparent character-pattern and edit-distance metrics between
    a non-standard token and a KBBI candidate.
    """
    s = slang.lower().strip()
    c_main = candidate.lower().strip().replace(" ", "")
    ed = levenshtein_distance(s, c_main)
    max_len = max(len(s), len(c_main), 1)
    lev_sim = max(0.0, 1.0 - (ed / max_len))

    subseq = subsequence_match_ratio(s, c_main)
    skel_s = consonant_skeleton(s)
    skel_c = consonant_skeleton(c_main)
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
    """Unified KBBI V dictionary + Indonesian slang lexicon + skeleton candidate index."""

    def __init__(self, data_dir: str | Path):
        self.data_dir = Path(data_dir)
        self.cache_path = self.data_dir / "lexicon_cache.pkl"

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
                    payload = pickle.load(f)
                self.kbbi_formal = payload["kbbi_formal"]
                self.kbbi_cakapan = payload["kbbi_cakapan"]
                self.kbbi_redirect = payload["kbbi_redirect"]
                self.baku_tidak_baku = payload["baku_tidak_baku"]
                self.slang_counts = payload["slang_counts"]
                self.skeleton_index = payload["skeleton_index"]
                self.collapsed_skel_index = payload["collapsed_skel_index"]
                self.word_freq_hint = payload["word_freq_hint"]
                return
            except Exception:
                pass
        self._build_from_sources()
        try:
            with open(self.cache_path, "wb") as f:
                pickle.dump(
                    {
                        "kbbi_formal": self.kbbi_formal,
                        "kbbi_cakapan": self.kbbi_cakapan,
                        "kbbi_redirect": self.kbbi_redirect,
                        "baku_tidak_baku": self.baku_tidak_baku,
                        "slang_counts": self.slang_counts,
                        "skeleton_index": self.skeleton_index,
                        "collapsed_skel_index": self.collapsed_skel_index,
                        "word_freq_hint": self.word_freq_hint,
                    },
                    f,
                    protocol=pickle.HIGHEST_PROTOCOL,
                )
        except Exception:
            pass

    def _build_from_sources(self) -> None:
        kbbi_path = self.data_dir / "kbbi_v.csv"
        if kbbi_path.exists():
            with open(kbbi_path, encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
            raw_redirects: Dict[str, str] = {}
            for r in rows:
                key_w = re.sub(r"\s*\(\d+\)\s*", "", (r.get("key") or "").strip().lower())
                sub = (r.get("submakna") or "").strip()
                kelas = (r.get("kelas") or "").lower()
                if sub.startswith("→") and key_w and re.fullmatch(r"[a-z]+", key_w):
                    target = re.sub(r"\s*\(\d+\)\s*", "", sub.lstrip("→ ").strip().lower())
                    if re.fullmatch(r"[a-z]+", target):
                        raw_redirects[key_w] = target
                    continue

                is_cak = "cakapan" in kelas
                nama_w = re.sub(
                    r"\s*\(\d+\)\s*", "", (r.get("nama") or "").strip().lower()
                ).replace(".", "")
                for w in (key_w, nama_w):
                    if w and re.fullmatch(r"[a-z]+(?:-[a-z]+)?", w):
                        if is_cak:
                            self.kbbi_cakapan.add(w)
                        else:
                            self.kbbi_formal.add(w)
                for col in ("kata_dasar", "kata_turunan", "gabungan_kata"):
                    for part in re.split(r"[;,]+", (r.get(col) or "").strip().lower()):
                        w = re.sub(r"\s*\(\d+\)\s*", "", part).strip()
                        if w and re.fullmatch(r"[a-z]+(?:-[a-z]+)?", w):
                            self.kbbi_formal.add(w)

            self.kbbi_redirect = {
                k: v for k, v in raw_redirects.items() if k not in self.kbbi_formal
            }

        # Ensure essential Indonesian function words are present in kbbi_formal
        self.kbbi_formal.update(SAFE_FORMAL_EXACT)
        # Keep 'semakin' as valid formal word even if KBBI points it to 'makin'
        self.kbbi_formal.add("semakin")
        self.kbbi_redirect.pop("semakin", None)

        # 2. daftar_baku_tidak_baku.csv
        btb_path = self.data_dir / "daftar_baku_tidak_baku.csv"
        if btb_path.exists():
            with open(btb_path, encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    s = (r.get("SALAH") or "").strip().lower()
                    b = (r.get("BENAR") or "").strip().lower()
                    if s and b and " " not in s and s != b:
                        self.baku_tidak_baku[s] = b
                        self.slang_counts[s][b] += 15
                        self.kbbi_formal.add(b)
                        # If a known non-standard spelling slipped into kbbi_formal, remove it
                        if s in self.kbbi_formal and s not in SAFE_FORMAL_EXACT:
                            self.kbbi_formal.discard(s)

        # 3. colloquial-indonesian-lexicon.csv
        colloq_path = self.data_dir / "colloquial-indonesian-lexicon.csv"
        if colloq_path.exists():
            with open(colloq_path, encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    sl = (r.get("slang") or "").strip().lower()
                    fm = (r.get("formal") or "").strip().lower()
                    if sl and fm and sl != fm:
                        add_canonical_lexicon_count(
                            self.slang_counts, self.word_freq_hint, sl, fm, weight=2
                        )

        # 4. IndoCollex informal_formal_dict.tsv & indocollex_full.csv
        tsv_path = self.data_dir / "informal_formal_dict.tsv"
        if tsv_path.exists():
            with open(tsv_path, encoding="utf-8") as f:
                for r in csv.DictReader(f, delimiter="\t"):
                    sl = (r.get("informal") or "").strip().lower()
                    fm = (r.get("formal") or "").strip().lower()
                    if sl and fm and sl != fm:
                        add_canonical_lexicon_count(
                            self.slang_counts, self.word_freq_hint, sl, fm, weight=10
                        )

        ic_path = self.data_dir / "indocollex_full.csv"
        if ic_path.exists():
            with open(ic_path, encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    sl = (r.get("transformed") or "").strip().lower()
                    fm = (r.get("original-for") or "").strip().lower()
                    if sl and fm and sl != fm:
                        add_canonical_lexicon_count(
                            self.slang_counts, self.word_freq_hint, sl, fm, weight=10
                        )

        # 5. Merge canonical colloquial-to-formal bridge
        equal_ambig = {"mkn", "bls", "bkn", "lg", "br", "pd", "th", "k", "d"}
        for sl, targets in COLLOQUIAL_TO_FORMAL_BRIDGE.items():
            if sl in equal_ambig:
                # Equalize top ambiguous formal candidates so FLAIR context arbitrates fairly
                top_val = max(self.slang_counts[sl].values(), default=20)
                base_w = max(20, top_val)
                for idx, tgt in enumerate(targets):
                    self.slang_counts[sl][tgt] = base_w if idx < 2 else max(10, base_w // 2)
                    self.word_freq_hint[tgt] += 10
            else:
                for idx, tgt in enumerate(targets):
                    weight = 25 if idx == 0 else 15
                    self.slang_counts[sl][tgt] += weight
                    self.word_freq_hint[tgt] += 10

        # Build consonant skeleton index over single-word formal KBBI words
        for w in sorted(self.kbbi_formal):
            if "-" in w or len(w) < 2:
                continue
            sk = consonant_skeleton(w)
            csk = collapsed_skeleton(w)
            self.skeleton_index[sk].append(w)
            if csk != sk:
                self.collapsed_skel_index[csk].append(w)

        # Sort skeleton buckets so common words appear first
        for sk in self.skeleton_index:
            self.skeleton_index[sk].sort(
                key=lambda x: (-self.word_freq_hint.get(x, 0), len(x), x)
            )
        for csk in self.collapsed_skel_index:
            self.collapsed_skel_index[csk].sort(
                key=lambda x: (-self.word_freq_hint.get(x, 0), len(x), x)
            )

    def is_kbbi_affixed_valid(self, word: str) -> Tuple[bool, Optional[str]]:
        """Check if word is valid KBBI directly or via standard Indonesian clitics/affixes."""
        w = word.lower()
        if w in self.kbbi_formal:
            return True, w

        # Reduplication e.g. jalan-jalan, buku-buku
        if "-" in w:
            parts = w.split("-")
            if len(parts) == 2 and parts[0] and parts[1]:
                ok1, _ = self.is_kbbi_affixed_valid(parts[0])
                ok2, _ = self.is_kbbi_affixed_valid(parts[1])
                if ok1 and ok2:
                    return True, w

        # Strip common enclitics & particles (-ku, -mu, -nya, -lah, -kah, -pun)
        for suf in ("ku", "mu", "nya", "lah", "kah", "pun"):
            if w.endswith(suf) and len(w) > len(suf) + 2:
                stem = w[: -len(suf)]
                if stem in self.kbbi_formal:
                    return True, stem

        # Strip common prefixes (di-, ke-, se-, ter-, ber-)
        for pref in ("di", "ke", "se", "ter", "ber"):
            if w.startswith(pref) and len(w) > len(pref) + 2:
                stem = w[len(pref) :]
                if stem in self.kbbi_formal:
                    return True, stem
                for suf in ("ku", "mu", "nya", "kan", "i", "an"):
                    if stem.endswith(suf) and len(stem) > len(suf) + 2:
                        if stem[: -len(suf)] in self.kbbi_formal:
                            return True, stem[: -len(suf)]

        return False, None

    def classify_token(self, token: str) -> Dict[str, object]:
        """Determine whether a token is standard KBBI, non-standard redirect, or OOV slang."""
        w = token.lower()
        if not re.fullmatch(r"[a-z]+(?:-[a-z]+)?", w):
            return {"status": "non_word", "needs_normalization": False, "reason": "Tanda baca / angka"}

        # Known non-standard redirect in KBBI / daftar_baku_tidak_baku
        if w in self.baku_tidak_baku:
            return {
                "status": "tidak_baku_ejaan",
                "needs_normalization": True,
                "reason": f"Ejaan tidak baku (KBBI -> {self.baku_tidak_baku[w]})",
            }
        if w in self.kbbi_redirect and w not in SAFE_FORMAL_EXACT:
            return {
                "status": "tidak_baku_ejaan",
                "needs_normalization": True,
                "reason": f"Bentuk tidak baku KBBI (-> {self.kbbi_redirect[w]})",
            }

        # Explicit known social-media abbreviations (even if colliding with rare KBBI entries like 'sy','lg','sm','tp','br')
        if w in AMBIGUOUS_KBBI_SLANG or w in COLLOQUIAL_TO_FORMAL_BRIDGE:
            if w not in SAFE_FORMAL_EXACT:
                return {
                    "status": "singkatan_gaul",
                    "needs_normalization": True,
                    "reason": "Singkatan / kata tidak baku media sosial",
                }

        # Check KBBI formal + Indonesian affixes
        valid, base = self.is_kbbi_affixed_valid(w)
        if valid:
            return {
                "status": "baku_kbbi",
                "needs_normalization": False,
                "reason": f"Kata baku KBBI ({base})",
            }

        # Check KBBI cakapan-only entries (e.g. 'enggak')
        if w in self.kbbi_cakapan:
            return {
                "status": "ragam_cakapan",
                "needs_normalization": True,
                "reason": "Ragam cakapan (perlu pembakuan KBBI)",
            }

        # Otherwise Out-of-Vocabulary (OOV)
        return {
            "status": "oov_tidak_baku",
            "needs_normalization": True,
            "reason": "Tidak ditemukan di KBBI V (OOV)",
        }

    def generate_candidates(self, token: str, max_candidates: int = 6) -> List[CandidateItem]:
        """
        Generate KBBI candidate normalizations using:
        1. KBBI redirects & daftar_baku_tidak_baku
        2. IndoCollex & Kamus Alay lexicon entries
        3. KBBI Consonant Skeleton inverted index
        4. Fallback Levenshtein similarity over KBBI words
        """
        w = token.lower()
        cand_sources: Dict[str, Tuple[str, float]] = {}

        def add_cand(word: str, source: str, prior: float) -> None:
            word = word.strip().lower()
            if not word or word == w:
                return
            if word in cand_sources:
                old_src, old_prior = cand_sources[word]
                merged_src = old_src if source in old_src else f"{old_src} + {source}"
                cand_sources[word] = (merged_src, max(old_prior, prior))
            else:
                cand_sources[word] = (source, prior)

        # 1. Explicit KBBI non-standard redirects
        if w in self.baku_tidak_baku:
            add_cand(self.baku_tidak_baku[w], "KBBI Tidak Baku", 1.0)
        if w in self.kbbi_redirect:
            add_cand(self.kbbi_redirect[w], "KBBI V Redirect", 1.0)

        # 2. Colloquial & IndoCollex mappings
        if w in self.slang_counts:
            top_items = self.slang_counts[w].most_common(6)
            max_cnt = top_items[0][1] if top_items else 1
            for fm, cnt in top_items:
                if cnt < 0.05 * max_cnt and fm not in COLLOQUIAL_TO_FORMAL_BRIDGE.get(w, []):
                    continue
                prior = min(1.0, 0.25 + 0.75 * (cnt / max_cnt))
                add_cand(fm, "Leksikon Kolokial", prior)

        # 3. Consonant skeleton exact match in KBBI
        sk = consonant_skeleton(w)
        csk = collapsed_skeleton(w)
        skel_hits = self.skeleton_index.get(sk, [])
        if w[0] not in VOWELS:
            same_start = [h for h in skel_hits if h.startswith(w[0])]
            skel_hits = same_start if same_start else skel_hits
        for hit in skel_hits[:8]:
            in_dict_bonus = 0.35 if hit in self.word_freq_hint else 0.15
            add_cand(hit, "Pola Konsonan KBBI", in_dict_bonus)

        if len(cand_sources) < max_candidates and csk in self.collapsed_skel_index:
            csk_hits = self.collapsed_skel_index[csk]
            if w[0] not in VOWELS:
                same_start_c = [h for h in csk_hits if h.startswith(w[0])]
                csk_hits = same_start_c if same_start_c else csk_hits
            for hit in csk_hits[:5]:
                add_cand(hit, "Pola Konsonan KBBI", 0.2)

        # 4. Edit-distance / subsequence search across KBBI if candidates still few
        if len(cand_sources) < 4 and len(w) >= 2:
            scored_fallback: List[Tuple[float, str]] = []
            first_c = w[0]
            min_l = max(2, len(w) - 1)
            max_l = min(len(w) + 5, 14)
            for kw in self.kbbi_formal:
                if "-" in kw or not (min_l <= len(kw) <= max_l):
                    continue
                if kw[0] != first_c and len(w) > 3:
                    continue
                sub = subsequence_match_ratio(w, kw)
                ed = levenshtein_distance(w, kw)
                if sub >= 0.75 or ed <= 2:
                    m = compute_spelling_metrics(w, kw)
                    freq_bonus = 0.12 if kw in self.word_freq_hint else 0.0
                    scored_fallback.append((m["spelling_score"] + freq_bonus, kw))
            scored_fallback.sort(reverse=True)
            for _, kw in scored_fallback[:6]:
                add_cand(kw, "Kemiripan Ejaan KBBI", 0.15)

        # 5. Also allow keeping original token as fallback candidate if nothing reasonable found
        if not cand_sources:
            add_cand(w, "Asli (Tidak Berubah)", 0.1)

        items: List[CandidateItem] = []
        for cand_word, (src, prior) in cand_sources.items():
            # Verify whether candidate (or all tokens in multi-word candidate) is in formal KBBI
            parts = cand_word.split()
            in_kbbi = all(
                (p in self.kbbi_formal) or self.is_kbbi_affixed_valid(p)[0]
                for p in parts
            )
            metrics = compute_spelling_metrics(w, cand_word)
            # Small tie-breaker boost for strictly formal KBBI words over cakapan-only words
            effective_prior = prior if in_kbbi else max(0.05, prior - 0.25)
            items.append(
                CandidateItem(
                    word=cand_word,
                    source=src,
                    in_kbbi=in_kbbi,
                    lexicon_prior=round(effective_prior, 4),
                    spelling_metrics=metrics,
                )
            )

        # Ensure known Lexicon / KBBI Redirect candidates are never evicted by rare skeleton coincidences
        lex_items = [x for x in items if ("Leksikon" in x.source or "KBBI Tidak Baku" in x.source or "KBBI V Redirect" in x.source)]
        other_items = [x for x in items if x not in lex_items]

        lex_items.sort(
            key=lambda x: (
                -(0.70 * x.lexicon_prior + 0.20 * x.spelling_metrics["spelling_score"] + (0.10 if x.in_kbbi else 0.0)),
                x.word,
            )
        )
        other_items.sort(
            key=lambda x: (
                -(0.45 * x.lexicon_prior + 0.45 * x.spelling_metrics["spelling_score"] + (0.10 if x.in_kbbi else 0.0)),
                x.word,
            )
        )
        combined = lex_items[:max_candidates]
        if len(combined) < max_candidates:
            combined.extend(other_items[: max_candidates - len(combined)])
        return combined

    def stats(self) -> Dict[str, int]:
        return {
            "kbbi_formal_words": len(self.kbbi_formal),
            "kbbi_cakapan_words": len(self.kbbi_cakapan),
            "kbbi_redirects": len(self.kbbi_redirect),
            "slang_lexicon_keys": len(self.slang_counts),
            "skeleton_buckets": len(self.skeleton_index),
        }
