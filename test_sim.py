import sys
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

model = SentenceTransformer('all-MiniLM-L6-v2')

doc_sentences = ["love: the most powerful human experiencerhjhvtrushyat love is one of the most profound and complex emotions that human beings experience."]
corpus_sentences = ["love is a profound emotion.", "Machine learning is a field of inquiry."]

doc_emb = model.encode(doc_sentences)
corp_emb = model.encode(corpus_sentences)

sims = cosine_similarity(doc_emb, corp_emb)
print(sims)
