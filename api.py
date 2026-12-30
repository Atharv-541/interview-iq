import re
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import FileResponse
from langchain_community.document_loaders import PyPDFLoader
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_groq import ChatGroq
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

load_dotenv()

# Saved inside data/ so Git ignores it (it contains text from your notes)
INDEX_FILE = Path("data/index.json")


def build_store(embeddings):
    pages = []
    for pdf in Path("data").rglob("*.pdf"):
        pages += PyPDFLoader(str(pdf)).load()

    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
    unique = {}
    for chunk in splitter.split_documents(pages):
        text = chunk.page_content.strip()
        if len(re.sub(r"http\S+", "", text)) > 100:
            unique[text] = chunk

    store = InMemoryVectorStore.from_documents(list(unique.values()), embeddings)
    store.dump(str(INDEX_FILE))
    return store


embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")

if INDEX_FILE.exists():
    print("Loading saved index...")
    store = InMemoryVectorStore.load(str(INDEX_FILE), embeddings)
else:
    print("Building index for the first time, please wait...")
    store = build_store(embeddings)

llm = ChatGroq(model="openai/gpt-oss-20b", temperature=0)

app = FastAPI(title="InterviewIQ")


@app.get("/ask")
def ask(question: str):
    context = ""
    sources = []
    for doc in store.similarity_search(question, k=4):
        name = Path(doc.metadata["source"]).name
        page = doc.metadata["page"] + 1
        context += f"[{name}, page {page}]\n{doc.page_content}\n\n"
        sources.append({"title": f"{name}, page {page}", "text": doc.page_content})

    prompt = f"""Answer the question using only the notes below.
Cite the file name and page for what you use.
If the notes do not contain the answer, say "Not found in your notes."

Notes:
{context}
Question: {question}"""

    return {"question": question, "answer": llm.invoke(prompt).content, "sources": sources}


@app.get("/health")
def health():
    return {"status": "ok"}


# Serve the React app if it has been built, otherwise the old page
DIST = Path("frontend/dist")


@app.get("/{path:path}")
def home(path: str = ""):
    if DIST.exists():
        asset = (DIST / path).resolve()
        if asset.is_file() and asset.is_relative_to(DIST.resolve()):
            return FileResponse(asset)
        return FileResponse(DIST / "index.html")
    return FileResponse("index.html")
