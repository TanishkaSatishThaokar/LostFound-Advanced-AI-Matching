# Advanced AI Lost & Found Matching

## Overview
The matcher is an explainable ensemble. It ranks open reports of the opposite type (lost ↔ found), then shows the strongest candidates on the existing item detail page. It never uses `verification_detail`; that field remains private for a human ownership check.

## Signals used
| Signal | Default weight | Method |
|---|---:|---|
| Semantic meaning | 25% | Sentence-Transformer `all-MiniLM-L6-v2` embeddings |
| Word relevance | 12% | Pairwise TF-IDF cosine similarity |
| Character similarity | 7% | Character trigram TF-IDF |
| Phrase similarity | 6% | RapidFuzz token-set similarity |
| Category | 10% | Exact category match |
| Colour | 9% | Colour-family normalization and overlap |
| Brand | 7% | Exact, token and fuzzy comparison |
| Appearance | 8% | Shape/material/design text comparison |
| Distinctive features | 8% | High-value unique-detail comparison |
| Location | 4% | Exact or partial campus-location match |
| Date | 4% | Exponential time-decay score |
| Image | 10% | Perceptual hash plus normalized RGB histogram |

Missing fields are omitted and weights are renormalized per pair. Explicit contradictions (different brands, conflicting colours, different categories) lower the final ranking score. Every match includes a feature-coverage percentage so a high score based on only a few fields is easier to recognize.

## Enable semantic AI (recommended)
The application works without a remote API. Install the optional semantic layer:

```powershell
pip install -r requirements-ai.txt
```

The first semantic match downloads `sentence-transformers/all-MiniLM-L6-v2` (roughly a few hundred MB, depending on the model package/runtime). Keep an internet connection available for this first download. Later runs use the local cached model. If the package or model is unavailable, the matcher automatically falls back to TF-IDF, character and fuzzy matching.

## Run
```powershell
pip install -r requirements.txt
pip install -r requirements-ai.txt
python manage.py migrate
python manage.py test items
python manage.py runserver
```

## Important interpretation
The 0–100 score is a **similarity ranking score, not a calibrated probability** that the item belongs to a person. Image features compare coarse visual patterns; they do not prove object identity. A human must verify the actual item and its private proof-of-ownership detail before returning it. More accurate matching also depends on users entering detailed, truthful descriptions and uploading clear photos.
