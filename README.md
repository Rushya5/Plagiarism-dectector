# Plagiarism Detection System using Sentence-BERT

This project implements an end-to-end plagiarism detection system with a Flask backend and a React frontend. It uses `sentence-transformers` to encode sentences and compares uploaded documents against a local corpus to detect semantic similarity (paraphrasing or exact copying).

## Project Structure
```
.
├── backend/
│   └── app.py                     # Flask API backend
├── corpus/
│   ├── nlp_basics.txt             # Sample corpus file
│   └── ml_basics.txt              # Sample corpus file
├── src/
│   ├── App.jsx
│   ├── main.jsx
│   └── PlagiarismDetector.jsx     # React frontend component
├── utils/
│   ├── preprocessing.py           # Text cleaning and tokenization
│   └── text_extraction.py         # PDF, DOCX, TXT extraction
├── corpus_preprocessing_script.py # Script to encode corpus into embeddings
├── requirements.txt               # Python dependencies
├── package.json                   # React dependencies
└── README.md                      # Instructions
```

## Step-by-Step Running Instructions

### 1. Setup Backend Environment
Open a terminal in the project root directory and create a virtual environment (optional but recommended):
```bash
python3 -m venv venv
source venv/bin/activate
```

Install the required Python dependencies:
```bash
pip install -r requirements.txt
```

### 2. Build the Corpus
Before running the server, you need to extract and encode sentences from your internal corpus. Place any `.txt`, `.pdf`, or `.docx` files in the `corpus/` folder (two samples are already provided). Then run:
```bash
python corpus_preprocessing_script.py
```
This will download the `all-MiniLM-L6-v2` SBERT model (on first run), process the documents, and create a `corpus_embeddings.pkl` file.

### 3. Start the Flask Backend
Run the backend server:
```bash
python backend/app.py
```
The Flask server will start at `http://localhost:5000`.

### 4. Setup and Run the Frontend
Open a **new** terminal window (keep the backend running) in the project root directory.
Install the Node.js dependencies:
```bash
npm install
```

Start the Vite React development server:
```bash
npm run dev
```
The frontend will be available at `http://localhost:5173`. 

### 5. Using the Tool
1. Open the frontend in your browser.
2. Click the upload area to select a single document (TXT, PDF, or DOCX).
3. Adjust the threshold slider (e.g., 75% for strict similarity, 50% for lenient).
4. Click **Run Analysis**.
5. The system will extract text, encode sentences, compare against the corpus, and highlight any plagiarized sentences.
