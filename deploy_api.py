import uuid
from io import BytesIO
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastembed import TextEmbedding
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_groq import ChatGroq
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

load_dotenv()


class LightEmbeddings(Embeddings):
    def __init__(self):
        self.model = TextEmbedding("sentence-transformers/all-MiniLM-L6-v2")

    def embed_documents(self, texts):
        return [v.tolist() for v in self.model.embed(texts, batch_size=8)]

    def embed_query(self, text):
        return self.embed_documents([text])[0]


# Each "## " section of the sample notes is one chunk
sections = Path("sample_notes.md").read_text(encoding="utf-8").split("## ")
docs = [
    Document(page_content=s.strip(), metadata={"title": s.splitlines()[0]})
    for s in sections
    if s.strip()
]

embeddings = LightEmbeddings()
store = InMemoryVectorStore.from_documents(docs, embeddings)

# Uploaded PDFs live in memory only. The random id keeps each visitor's file separate.
uploads = {}
MAX_BYTES, MAX_PAGES, MAX_FILES, MAX_CHUNKS = 5_000_000, 30, 5, 150
llm = ChatGroq(model="openai/gpt-oss-20b", temperature=0)

app = FastAPI(title="InterviewIQ")


@app.post("/upload")
def upload(file: UploadFile):
    data = file.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "The PDF must be under 5 MB")
    try:
        pages = PdfReader(BytesIO(data)).pages
        if len(pages) > MAX_PAGES:
            raise HTTPException(400, f"The PDF must be {MAX_PAGES} pages or fewer")
        texts = [page.extract_text() or "" for page in pages]
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(400, "This file could not be read as a PDF")

    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
    chunks = [
        Document(page_content=c, metadata={"title": f"{file.filename}, page {n}"})
        for n, text in enumerate(texts, 1)
        for c in splitter.split_text(text)
    ]
    if not chunks:
        raise HTTPException(400, "No text found. Scanned PDFs are not supported")
    if len(chunks) > MAX_CHUNKS:
        raise HTTPException(400, "This PDF has too much text. Try a shorter one")

    doc_id = uuid.uuid4().hex
    uploads[doc_id] = InMemoryVectorStore.from_documents(chunks, embeddings)
    while len(uploads) > MAX_FILES:  # drop the oldest to save memory
        uploads.pop(next(iter(uploads)))
    return {"id": doc_id, "name": file.filename}


@app.get("/ask")
def ask(question: str, doc_id: str = ""):
    if len(question) > 300:
        raise HTTPException(400, "Question is too long")

    context = ""
    sources = []
    target = uploads.get(doc_id) if doc_id else store
    if target is None:
        raise HTTPException(404, "That PDF is no longer on the server. Upload it again")
    for doc in target.similarity_search(question, k=3):
        context += f"[{doc.metadata['title']}]\n{doc.page_content}\n\n"
        sources.append({"title": doc.metadata['title'], "text": doc.page_content})

    prompt = f"""Answer the question using only the notes below.
Cite the section title you use.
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
