import os
import sys
import pickle
import numpy as np
from flask import Flask, request, jsonify
from flask_cors import CORS
from werkzeug.utils import secure_filename
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

# Add the project root to sys.path so 'utils' can be imported
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.text_extraction import extract_text
from utils.preprocessing import get_sentences

app = Flask(__name__)
CORS(app)

UPLOAD_FOLDER = 'uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

EMBEDDINGS_FILE = 'corpus_embeddings.pkl'
MODEL_NAME = 'all-MiniLM-L6-v2'

# Load model globally
print(f"Loading SBERT model ({MODEL_NAME})...")
model = SentenceTransformer(MODEL_NAME)

# Load corpus globally
corpus_data = []
if os.path.exists(EMBEDDINGS_FILE):
    print("Loading corpus embeddings...")
    with open(EMBEDDINGS_FILE, 'rb') as f:
        corpus_data = pickle.load(f)
else:
    print(f"Warning: {EMBEDDINGS_FILE} not found. Corpus is empty. Please run corpus_preprocessing_script.py")

@app.route('/api/analyze', methods=['POST'])
def analyze_document():
    if 'file' not in request.files:
        return jsonify({'error': 'No file part in the request'}), 400
        
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
        
    threshold = request.form.get('threshold', 75, type=float) / 100.0

    if file:
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        try:
            # 1. Extract and preprocess
            text = extract_text(filepath)
            sentences = get_sentences(text)
            
            if not sentences:
                return jsonify({'error': 'No valid sentences could be extracted from the document.'}), 400
            
            if not corpus_data:
                return jsonify({'error': 'Internal corpus is empty. Please build corpus first.'}), 500
                
            # Prepare corpus vectors
            corpus_embeddings = np.array([item['embedding'] for item in corpus_data])
            
            # 2. Embed uploaded document sentences
            doc_embeddings = model.encode(sentences, show_progress_bar=False)
            
            # 3. Compute similarities
            # doc_embeddings shape: (num_sentences, embedding_dim)
            # corpus_embeddings shape: (corpus_size, embedding_dim)
            similarities = cosine_similarity(doc_embeddings, corpus_embeddings)
            
            # 4. Find matches
            results = []
            plagiarized_count = 0
            
            for i, sent in enumerate(sentences):
                # Get max similarity for this sentence against the corpus
                max_sim_idx = np.argmax(similarities[i])
                max_sim_score = similarities[i][max_sim_idx]
                
                status = "clean"
                if max_sim_score >= threshold:
                    status = "plagiarized"
                    plagiarized_count += 1
                elif max_sim_score >= threshold * 0.8:
                    status = "suspicious"
                    
                match_info = {
                    "text": sent,
                    "status": status,
                    "similarity": round(float(max_sim_score) * 100, 2),
                    "source": corpus_data[max_sim_idx]['source'] if status != "clean" else None,
                    "matchedExcerpt": corpus_data[max_sim_idx]['sentence'] if status != "clean" else None
                }
                results.append(match_info)
                
            # 5. Aggregate
            plagiarism_percentage = (plagiarized_count / len(sentences)) * 100
            
            response = {
                "overallSimilarity": round(plagiarism_percentage, 2),
                "verdict": "Plagiarized" if plagiarism_percentage >= (threshold * 100) else ("Suspicious" if plagiarism_percentage >= (threshold * 80) else "Clean"),
                "sentences": results,
                "sources": _aggregate_sources(results, threshold)
            }
            
            # Cleanup upload
            os.remove(filepath)
            
            return jsonify(response)
            
        except Exception as e:
            if os.path.exists(filepath):
                os.remove(filepath)
            return jsonify({'error': str(e)}), 500

def _aggregate_sources(sentences, threshold):
    sources = {}
    for s in sentences:
        if s['status'] != 'clean' and s['source']:
            src = s['source']
            if src not in sources:
                sources[src] = {
                    "title": src,
                    "matchedSentences": 0,
                    "highestSimilarity": 0,
                    "excerpt": s['matchedExcerpt'],
                    "corpus": "academic" # default or dummy for UI compatibility
                }
            sources[src]["matchedSentences"] += 1
            if s['similarity'] > sources[src]["highestSimilarity"]:
                sources[src]["highestSimilarity"] = s['similarity']
                sources[src]["excerpt"] = s['matchedExcerpt']
                
    result_sources = []
    for src, data in sources.items():
        result_sources.append({
            "title": data["title"],
            "url": None,
            "similarity": data["highestSimilarity"],
            "corpus": data["corpus"],
            "matchedSentences": data["matchedSentences"],
            "excerpt": data["excerpt"]
        })
        
    return sorted(result_sources, key=lambda x: x["similarity"], reverse=True)

if __name__ == '__main__':
    app.run(debug=True, port=5000)
