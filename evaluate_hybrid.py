import csv
import re
from pathlib import Path

from langchain_core.vectorstores import InMemoryVectorStore
from langchain_huggingface import HuggingFaceEmbeddings
from rank_bm25 import BM25Okapi

embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
store = InMemoryVectorStore.load("data/index.json", embeddings)
items = list(store.store.values())  # every saved chunk


def words(text):
    return re.findall(r"[a-z0-9]+", text.lower())


bm25 = BM25Okapi([words(item["text"]) for item in items])


def hybrid_search(question, k=4):
    # Two ranked lists: by meaning and by exact words
    by_meaning = [d.page_content for d in store.similarity_search(question, k=20)]
    scores = bm25.get_scores(words(question))
    best = sorted(range(len(items)), key=lambda i: scores[i], reverse=True)[:20]
    by_words = [items[i]["text"] for i in best]

    # Reciprocal Rank Fusion: a higher position in either list gives more points
    points = {}
    for ranked in (by_meaning, by_words):
        for rank, text in enumerate(ranked):
            points[text] = points.get(text, 0) + 1 / (60 + rank + 1)

    metadata = {item["text"]: item["metadata"] for item in items}
    top = sorted(points, key=points.get, reverse=True)[:k]
    return [metadata[text] for text in top]


def clean(name):
    return re.sub(r"\s*\(\d+\)", "", name).lower()


with open("questions.csv", newline="", encoding="utf-8-sig") as f:
    rows = list(csv.DictReader(f))

hits = 0
for row in rows:
    found = [(Path(m["source"]).name, m["page"] + 1) for m in hybrid_search(row["question"])]
    ok = any(clean(n) == clean(row["file"]) and p == int(row["page"]) for n, p in found)
    hits += ok
    if not ok:
        print("FAIL -", row["question"])
        print("     expected page", row["page"], "but got", [p for _, p in found])

print(f"\nHybrid search, correct page in top 4: {hits}/{len(rows)}")
