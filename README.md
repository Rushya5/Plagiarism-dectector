# Plagiarism Detector — Production-Quality NLP System

Single-input plagiarism detection using **Sentence-BERT** contextual embeddings, **FAISS** fast search, and a React frontend with sentence-level highlighting.

---

## Project Structure

```
Plagiarism_Detector/
├── backend/
│   ├── __init__.py
│   ├── app.py                  # Flask REST API (all endpoints)
│   ├── plagiarism_engine.py    # Core engine: SBERT + FAISS + metrics
│   ├── preprocessing.py        # Text cleaning / sentence tokenisation
│   └── similarity.py           # Cosine similarity utilities
│
├── corpus/                     # Source documents for comparison
│   ├── nlp_basics.txt
│   ├── ml_basics.txt
│   ├── deep_learning.txt
│   └── academic_writing.txt
│
├── models/
│   └── corpus_embeddings.pkl   # Pre-computed embeddings (generated)
│
├── utils/
│   ├── __init__.py
│   ├── text_extraction.py      # PDF / DOCX / TXT extraction
│   ├── preprocessing.py        # Shared preprocessing utilities
│   └── file_handler.py         # Upload validation & cleanup
│
├── src/                        # React + Vite frontend
│   ├── PlagiarismDetector.jsx  # Main UI component
│   ├── App.jsx
│   ├── index.css               # Design system / CSS variables
│   └── main.jsx
│
├── corpus_preprocessing_script.py   # Build corpus embeddings
├── run_backend.py                   # Start Flask server
├── requirements.txt
└── package.json
```

---

## Quick Start

### 1. Install Python dependencies

```bash
# Create and activate a virtual environment (recommended)
python -m venv venv
source venv/bin/activate        # macOS / Linux
# venv\Scripts\activate         # Windows

pip install -r requirements.txt
```

> **Note on FAISS:** `faiss-cpu` is listed in requirements.txt. If installation fails on your platform, the system automatically falls back to sklearn cosine similarity — no functionality is lost.

### 2. Build corpus embeddings

```bash
python corpus_preprocessing_script.py
```

This scans the `corpus/` folder, encodes all sentences with SBERT, and saves `models/corpus_embeddings.pkl`.

To use a custom corpus directory:
```bash
python corpus_preprocessing_script.py --corpus /path/to/docs --out models/corpus_embeddings.pkl
```

### 3. Start the Flask backend

```bash
python run_backend.py
```

Server starts at `http://localhost:5000`.

### 4. Start the React frontend

```bash
npm install
npm run dev
```

Frontend starts at `http://localhost:5173`. Open it in your browser.

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET`  | `/api/health` | Server + corpus status |
| `GET`  | `/api/corpus/status` | Corpus metadata |
| `POST` | `/api/corpus/rebuild` | Hot-reload corpus without restart |
| `POST` | `/api/analyze` | Analyse uploaded document |
| `POST` | `/api/evaluate` | Multi-threshold evaluation |

### POST /api/analyze

**Form fields:**
- `file` — PDF, DOCX, or TXT (required)
- `threshold` — similarity threshold 0–100 (default: 75)
- `topN` — top-N corpus matches per sentence (default: 3)

**Response:**
```json
{
  "overallSimilarity": 42.5,
  "verdict": "Suspicious",
  "totalSentences": 8,
  "plagiarizedCount": 2,
  "suspiciousCount": 2,
  "plagiarismPercentage": 42.5,
  "highestSimilarityScore": 94.3,
  "highestSimilaritySentence": "...",
  "sentences": [
    {
      "text": "...",
      "status": "plagiarized",
      "similarity": 94.3,
      "source": "nlp_basics.txt",
      "matchedExcerpt": "...",
      "topMatches": [...]
    }
  ],
  "sources": [...],
  "metrics": {
    "precision": 1.0,
    "recall": 1.0,
    "f1Score": 1.0
  },
  "threshold": 75.0
}
```

---

## Features

| Feature | Implementation |
|---------|---------------|
| Single file upload | PDF / DOCX / TXT |
| Text extraction | PyPDF2, python-docx, UTF-8/latin-1 fallback |
| Preprocessing | NLTK sentence tokenisation, whitespace normalisation |
| Embeddings | Sentence-BERT `all-MiniLM-L6-v2` |
| Fast search | FAISS IndexFlatIP (cosine via L2-normalised vectors) |
| Fallback search | sklearn cosine similarity |
| Batch processing | Configurable batch size (default 64) |
| Threshold detection | Plagiarised ≥ T, Suspicious ≥ 0.8T, Clean < 0.8T |
| Paraphrase detection | Handled by SBERT semantic embeddings |
| Top-N matches | Returns top-3 corpus matches per sentence |
| Aggregation | Total / plagiarised / suspicious counts + % |
| Evaluation metrics | Precision, Recall, F1 (threshold-based pseudo labels) |
| Threshold tuning | `/api/evaluate` endpoint tests multiple thresholds |
| UI highlighting | Red = plagiarised, Yellow = suspicious |
| Hover tooltips | Similarity score + source + matched excerpt |
| Report tab | Full structured summary |
| Hot corpus reload | `/api/corpus/rebuild` without server restart |

---

## Adding Documents to the Corpus

1. Drop `.txt`, `.pdf`, or `.docx` files into the `corpus/` folder.
2. Re-run `python corpus_preprocessing_script.py`.
3. Either restart the server or call `POST /api/corpus/rebuild`.

---

## Threshold Tuning

Test how different thresholds affect detection on a document:

```bash
curl -X POST http://localhost:5000/api/evaluate \
  -F "file=@your_document.txt" \
  -F "thresholds=50,60,70,75,80,85,90"
```

Response shows plagiarised/suspicious counts at each threshold level.
