from pathlib import Path
from langchain_community.document_loaders import PyPDFLoader
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

pages = []
for pdf in Path("data").rglob("*.pdf"):
    pages += PyPDFLoader(str(pdf)).load()

splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
chunks = splitter.split_documents(pages)

import re

unique = {}
for chunk in chunks:
    text = chunk.page_content.strip()
    words_only = re.sub(r"http\S+", "", text)
    if len(words_only) > 100:
        unique[text] = chunk
chunks = list(unique.values())

model = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")

print("Embedding", len(chunks), "chunks, please wait...")
store = InMemoryVectorStore.from_documents(chunks, model)

while True:
    question = input("\nAsk a question (or type exit): ")
    if question == "exit":
        break
    for doc in store.similarity_search(question, k=3):
        name = Path(doc.metadata["source"]).name
        print(f"\n--- {name}, page {doc.metadata['page'] + 1} ---")
        print(doc.page_content[:300])