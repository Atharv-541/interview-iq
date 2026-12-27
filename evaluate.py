import csv
import re
from pathlib import Path

from langchain_core.vectorstores import InMemoryVectorStore
from langchain_huggingface import HuggingFaceEmbeddings

embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
# Uses the index that api.py saved, so it tests exactly what your app searches
store = InMemoryVectorStore.load("data/index.json", embeddings)


def clean(name):
    # Treat "notes (1).pdf" and "notes.pdf" as the same file
    return re.sub(r"\s*\(\d+\)", "", name).lower()


with open("questions.csv", newline="", encoding="utf-8-sig") as f:
    rows = list(csv.DictReader(f))

hits = 0
for row in rows:
    docs = store.similarity_search(row["question"], k=4)
    found = [(Path(d.metadata["source"]).name, d.metadata["page"] + 1) for d in docs]
    ok = any(clean(n) == clean(row["file"]) and p == int(row["page"]) for n, p in found)
    hits += ok
    print("PASS" if ok else "FAIL", "-", row["question"])
    if not ok:
        print("     expected page", row["page"], "but got", [p for _, p in found])

print(f"\nCorrect page in top 4: {hits}/{len(rows)}")
