# Lost & Found — Advanced AI Matching (VS Code)

## Windows setup
1. Extract the ZIP.
2. Open the extracted `lostfound` folder in VS Code.
3. Open Terminal → New Terminal and run:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python manage.py migrate
python manage.py test items
python manage.py runserver
```

Open http://127.0.0.1:8000/

If PowerShell blocks activation, use Command Prompt in VS Code and run `.venv\Scripts\activate.bat`.

## Turn on the semantic AI layer (recommended)
The core engine works locally without a paid API. To add meaning-based language embeddings, run:

```powershell
pip install -r requirements-ai.txt
```

The first use downloads `all-MiniLM-L6-v2`; keep internet access available for that one-time model download. Afterward it runs locally from the model cache. If the optional model is missing/unavailable, matching automatically falls back to the local TF-IDF + character + fuzzy ensemble.

## What is included
- `items/matching.py`: advanced ensemble matcher and explainable scoring.
- `MATCHING_ALGORITHM.md`: full algorithm and scoring explanation.
- `requirements-ai.txt`: optional semantic AI dependency.
- `items/tests.py`: matching regression tests.
- Existing Django pages, login, reporting flow, database and UI are retained.

## Notes
- The AI ranking is not a probability or proof of ownership.
- The hidden verification detail is excluded from matching and must stay private.
- Human/admin verification is required before an item is marked returned/resolved.
