# build_vector_index.py

import os, json, faiss
from sentence_transformers import SentenceTransformer
from bs4 import BeautifulSoup
from sklearn.preprocessing import normalize

model = SentenceTransformer("BAAI/bge-small-en")  # Or your preferred model

def extract_text_from_html(html):
    soup = BeautifulSoup(html, "html.parser")
    paragraphs = soup.find_all("p")
    return "\n".join(p.get_text().strip() for p in paragraphs)

docs, metas = [], []
for file in os.listdir("cached_pages"):
    if not file.endswith(".html"):
        continue
    with open(f"cached_pages/{file}", "r", encoding="utf-8") as f:
        html = f.read()
    text = extract_text_from_html(html)
    if len(text) > 100:
        docs.append(text)
        metas.append({"source": file})

embeddings = model.encode(docs, show_progress_bar=True)
embeddings = normalize(embeddings)

faiss_index = faiss.IndexFlatIP(embeddings.shape[1])
faiss_index.add(embeddings)

faiss.write_index(faiss_index, "company_docs.index")
with open("meta.json", "w", encoding="utf-8") as f:
    json.dump(metas, f)
with open("docs.json", "w", encoding="utf-8") as f:
    json.dump(docs, f)
