import os
import pickle
from sentence_transformers import SentenceTransformer
from utils.text_extraction import extract_text
from utils.preprocessing import get_sentences

CORPUS_DIR = 'corpus'
EMBEDDINGS_FILE = 'corpus_embeddings.pkl'
MODEL_NAME = 'all-MiniLM-L6-v2'

def build_corpus():
    print(f"Loading Sentence-BERT model: {MODEL_NAME}...")
    model = SentenceTransformer(MODEL_NAME)
    
    if not os.path.exists(CORPUS_DIR):
        os.makedirs(CORPUS_DIR)
        print(f"Created '{CORPUS_DIR}' directory. Please add some .txt, .pdf, or .docx files to it.")
        return

    corpus_data = []
    
    files = [f for f in os.listdir(CORPUS_DIR) if f.lower().endswith(('.txt', '.pdf', '.docx'))]
    if not files:
        print(f"No valid files found in '{CORPUS_DIR}'. Add some files and run again.")
        return
        
    print(f"Processing {len(files)} files from '{CORPUS_DIR}'...")
    
    for filename in files:
        filepath = os.path.join(CORPUS_DIR, filename)
        try:
            print(f"Extracting text from: {filename}")
            text = extract_text(filepath)
            sentences = get_sentences(text)
            
            if not sentences:
                print(f"Warning: No valid sentences found in {filename}.")
                continue
                
            print(f"Extracted {len(sentences)} sentences. Generating embeddings...")
            embeddings = model.encode(sentences, show_progress_bar=False)
            
            for i, sent in enumerate(sentences):
                corpus_data.append({
                    'source': filename,
                    'sentence': sent,
                    'embedding': embeddings[i]
                })
        except Exception as e:
            print(f"Error processing {filename}: {e}")
            
    if corpus_data:
        print(f"Saving {len(corpus_data)} embedded sentences to {EMBEDDINGS_FILE}...")
        with open(EMBEDDINGS_FILE, 'wb') as f:
            pickle.dump(corpus_data, f)
        print("Corpus preprocessing complete.")
    else:
        print("No data extracted. Embeddings not saved.")

if __name__ == '__main__':
    build_corpus()
