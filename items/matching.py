"""
Advanced explainable Lost & Found matching engine.

Ensemble:
- Sentence-transformer semantic embeddings (optional, strongest text signal)
- Word TF-IDF and character n-gram TF-IDF
- RapidFuzz fuzzy phrase matching
- Attribute-level colour/brand/appearance/unique-feature comparison
- Soft date and campus-location proximity
- Perceptual image hash + colour histogram
- Contradiction penalties and confidence/coverage reporting

The displayed score is a ranking score, NOT a probability of ownership.
The private verification_detail field is intentionally never read here.
"""
from __future__ import annotations

from collections import Counter
from datetime import date
from functools import lru_cache
import math
import re
import unicodedata

try:
    from rapidfuzz import fuzz
except Exception:
    fuzz = None

try:
    from PIL import Image
except Exception:
    Image = None

try:
    import imagehash
except Exception:
    imagehash = None

try:
    from sentence_transformers import SentenceTransformer
except Exception:
    SentenceTransformer = None

STOP = set("""
a an the and or of for with in on at to from is was were my i it this that
has have had its their his her some very small large medium item please found
lost near around
""".split())

SYNONYMS = {
    "mobile": {"phone", "smartphone", "cellphone"}, "phone": {"mobile", "smartphone"},
    "bag": {"backpack", "rucksack", "schoolbag"}, "backpack": {"bag", "rucksack"},
    "earbuds": {"earphones", "headphones", "airpods"}, "earphones": {"earbuds", "headphones"},
    "wallet": {"purse", "cardholder"}, "bottle": {"flask", "waterbottle"},
    "spectacles": {"glasses", "eyeglasses"}, "id": {"identity", "card"},
    "sneakers": {"shoes", "trainers"}, "keys": {"key"},
    "grey": {"gray"}, "navy": {"navyblue", "darkblue"},
    "laptop": {"notebookcomputer"}, "charger": {"adapter", "chargingcable"},
}

COLOUR_GROUPS = {
    "black": {"black", "jet black", " charcoal"},
    "white": {"white", "ivory", "cream", "off white"},
    "blue": {"blue", "navy", "sky blue", "royal blue", "dark blue", "light blue"},
    "red": {"red", "maroon", "burgundy", "crimson"},
    "green": {"green", "olive", "mint", "teal"},
    "grey": {"grey", "gray", "silver", "charcoal"},
    "brown": {"brown", "tan", "beige", "khaki"},
    "pink": {"pink", "rose", "magenta"},
    "purple": {"purple", "violet", "lavender"},
    "yellow": {"yellow", "gold", "mustard"},
    "orange": {"orange", "rust"},
}

WEIGHTS = {
    "semantic": .25, "word": .12, "character": .07, "fuzzy": .06,
    "category": .10, "colour": .09, "brand": .07, "appearance": .08,
    "features": .08, "location": .04, "date": .04, "image": .10,
}


def _norm(value):
    value = unicodedata.normalize("NFKD", str(value or "")).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()


SYNONYMS = {
    "rucksack": "backpack",
    "knapsack": "backpack",
    "earphones": "earbuds",
    "earpods": "earbuds",
    "mobile": "phone",
    "cellphone": "phone",
    "smartphone": "phone",
    "notebook": "laptop",
    "eyeglasses": "glasses",
    "spectacles": "glasses",
}

def _tokens(value):
    return [
        SYNONYMS.get(t, t)
        for t in _norm(value).split()
        if t not in STOP and len(t) > 1
    ]


def _expand(value):
    out = set(_tokens(value))
    for token in list(out):
        out.update(SYNONYMS.get(token, ()))
    return out


def _cosine(a, b):
    if not a or not b:
        return 0.0
    dot = sum(v * b.get(k, 0.0) for k, v in a.items())
    na = math.sqrt(sum(v*v for v in a.values()))
    nb = math.sqrt(sum(v*v for v in b.values()))
    return dot / (na * nb) if na and nb else 0.0


def _tfidf_pair(text_a, text_b, char=False):
    if char:
        def grams(s):
            s = "  " + _norm(s) + "  "
            return Counter(s[i:i+3] for i in range(max(0, len(s)-2)))
        ca, cb = grams(text_a), grams(text_b)
        df = {k: int(k in ca) + int(k in cb) for k in set(ca) | set(cb)}
        n = 2
        def vec(c):
            return {k: (1 + math.log(v)) * (math.log((n+1)/(df[k]+1))+1)
                    for k, v in c.items()}
        return _cosine(vec(ca), vec(cb))
    ca, cb = Counter(_tokens(text_a)), Counter(_tokens(text_b))
    vocab = set(ca) | set(cb)
    df = {k: int(k in ca) + int(k in cb) for k in vocab}
    def vec(c):
        return {k: (1 + math.log(v)) * (math.log(3/(df[k]+1))+1)
                for k, v in c.items()}
    return _cosine(vec(ca), vec(cb))


def _set_similarity(a, b):
    aa, bb = _expand(a), _expand(b)
    return len(aa & bb) / len(aa | bb) if aa and bb else None


def _fuzzy(a, b):
    if not a or not b:
        return None
    if fuzz:
        return fuzz.token_set_ratio(_norm(a), _norm(b)) / 100
    return _set_similarity(a, b)


def _semantic_model():
    if SentenceTransformer is None:
        return None
    try:
        return SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    except Exception:
        return None


@lru_cache(maxsize=1)
def _get_semantic_model():
    return _semantic_model()


@lru_cache(maxsize=512)
def _embedding(text):
    model = _get_semantic_model()
    if model is None or not text.strip():
        return None
    try:
        return model.encode(text, normalize_embeddings=True).tolist()
    except Exception:
        return None


def _semantic(a, b):
    va, vb = _embedding(a), _embedding(b)
    if va is None or vb is None:
        return None
    # cosine for normalized vectors, mapped from [-1,1] into [0,1]
    return max(0.0, min(1.0, (sum(x*y for x, y in zip(va, vb)) + 1) / 2))


def _text(item):
    return " ".join(str(getattr(item, k, "") or "") for k in
                    ("title", "description", "appearance", "distinctive_features", "brand", "color"))


def _date_score(a, b):
    da, db = getattr(a, "date_event", None), getattr(b, "date_event", None)
    if not da or not db:
        return None
    days = abs((da-db).days)
    # Reports made close together are more likely related; gradual decay.
    return math.exp(-days / 18.0)


def _location_score(a, b):
    la, lb = _norm(getattr(a, "location", "")), _norm(getattr(b, "location", ""))
    if not la or not lb:
        return None
    if la == lb:
        return 1.0
    # Soft overlap for locations such as "Block A - Lab" vs "Block A".
    return 0.65 if la in lb or lb in la else 0.0


def _category_score(a, b):
    ca, cb = _norm(getattr(a, "category", "")), _norm(getattr(b, "category", ""))
    if not ca or not cb:
        return None
    return 1.0 if ca == cb else 0.0


def _colour_family(value):
    text = _norm(value)
    if not text:
        return set()
    found = set()
    for family, variants in COLOUR_GROUPS.items():
        if any(_norm(v) in text for v in variants):
            found.add(family)
    return found


def _colour_score(a, b):
    ca = _colour_family(getattr(a, "color", ""))
    cb = _colour_family(getattr(b, "color", ""))
    if not ca or not cb:
        return None
    return len(ca & cb) / len(ca | cb)


def _attribute(a, b, field):
    av, bv = getattr(a, field, "") or "", getattr(b, field, "") or ""
    if not str(av).strip() or not str(bv).strip():
        return None
    exact = _norm(av) == _norm(bv)
    token = _set_similarity(av, bv) or 0.0
    fuzzy = _fuzzy(av, bv) or 0.0
    return max(1.0 if exact else 0.0, 0.65 * token + 0.35 * fuzzy)


def _image_features(item):
    if Image is None or not getattr(item, "image", None):
        return None
    try:
        item.image.open("rb")
        with Image.open(item.image) as source:
            im = source.convert("RGB").resize((64, 64))
            hist = []
            for channel in range(3):
                counts = [0] * 16
                for px in im.getdata():
                    counts[min(15, px[channel] // 16)] += 1
                total = sum(counts) or 1
                hist.extend(v / total for v in counts)
            phash = str(imagehash.phash(im)) if imagehash else None
            return hist, phash
    except Exception:
        return None
    finally:
        try:
            item.image.close()
        except Exception:
            pass


def _image_score(a, b):
    fa, fb = _image_features(a), _image_features(b)
    if not fa or not fb:
        return None
    ha, hb = fa[0], fb[0]
    histogram = sum(min(x, y) for x, y in zip(ha, hb)) / 3.0
    if fa[1] and fb[1]:
        # Perceptual hash similarity complements colour; it is not object recognition.
        distance = bin(int(fa[1], 16) ^ int(fb[1], 16)).count("1")
        perceptual = 1.0 - distance / 64.0
        return 0.45 * histogram + 0.55 * perceptual
    return histogram


def _contradiction_penalty(a, b, signals):
    penalty = 0.0
    # Strongly conflicting explicit brands or colours should lower a match.
    brand_a, brand_b = _norm(getattr(a, "brand", "")), _norm(getattr(b, "brand", ""))
    if brand_a and brand_b and brand_a != brand_b:
        penalty += 0.07
    colour = signals.get("colour")
    if colour is not None and colour == 0:
        penalty += 0.06
    category = signals.get("category")
    if category == 0:
        penalty += 0.18
    return penalty


def _reasons(signals, penalty):
    reasons = []
    labels = {
        "semantic": "Descriptions have similar meaning",
        "word": "Important description keywords overlap",
        "character": "Wording and spelling patterns are similar",
        "fuzzy": "Related phrases were detected",
        "category": "Same item category",
        "colour": "Similar colour family",
        "brand": "Brand information is similar",
        "appearance": "Shape, material or design details are similar",
        "features": "Distinctive identifying features overlap",
        "location": "Same or nearby reported location",
        "date": "Reported within a similar time period",
        "image": "Uploaded photos have similar visual patterns",
    }
    for key in sorted(signals, key=lambda k: WEIGHTS.get(k, 0), reverse=True):
        if signals[key] is not None and signals[key] >= 0.58:
            reasons.append(labels[key])
    if penalty:
        reasons.append("Some conflicting details reduced the score")
    return reasons[:6]


def match_items(target, candidates, limit=8, min_score=30):
    """Rank open opposite-type reports with explainable ensemble scores."""
    candidates = [x for x in candidates if x.pk != target.pk
                  and getattr(x, "status", "open") == "open"
                  and getattr(x, "item_type", None) != target.item_type]
    results = []
    target_text = _text(target)
    for candidate in candidates:
        candidate_text = _text(candidate)
        signals = {
            "semantic": _semantic(target_text, candidate_text),
            "word": _tfidf_pair(target_text, candidate_text),
            "character": _tfidf_pair(target_text, candidate_text, char=True),
            "fuzzy": _fuzzy(target_text, candidate_text),
            "category": _category_score(target, candidate),
            "colour": _colour_score(target, candidate),
            "brand": _attribute(target, candidate, "brand"),
            "appearance": _attribute(target, candidate, "appearance"),
            "features": _attribute(target, candidate, "distinctive_features"),
            "location": _location_score(target, candidate),
            "date": _date_score(target, candidate),
            "image": _image_score(target, candidate),
        }
        active = {k: v for k, v in signals.items() if v is not None}
        weight_total = sum(WEIGHTS[k] for k in active)
        raw = (sum(active[k] * WEIGHTS[k] for k in active) / weight_total) if weight_total else 0
        penalty = _contradiction_penalty(target, candidate, signals)
        score = max(0.0, min(100.0, raw * 100 - penalty * 100))
        coverage = round(weight_total / sum(WEIGHTS.values()) * 100)
        semantic_enabled = signals["semantic"] is not None
        confidence = ("High evidence" if score >= 78 and coverage >= 55 else
                      "Good candidate" if score >= 58 and coverage >= 35 else
                      "Needs review")
        results.append({
            "item": candidate, "score": round(score), "reasons": _reasons(signals, penalty),
            "confidence": confidence, "coverage": coverage,
            "semantic_enabled": semantic_enabled,
            "signals": {k: round(v * 100) for k, v in signals.items() if v is not None},
        })
    results.sort(key=lambda r: (r["score"], r["coverage"]), reverse=True)
    return [r for r in results if r["score"] >= min_score][:limit]
