from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastembed import TextEmbedding
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_groq import ChatGroq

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

store = InMemoryVectorStore.from_documents(docs, LightEmbeddings())
llm = ChatGroq(model="openai/gpt-oss-20b", temperature=0)

app = FastAPI(title="InterviewIQ")


@app.get("/ask")
def ask(question: str):
    if len(question) > 300:
        raise HTTPException(400, "Question is too long")

    context = ""
    for doc in store.similarity_search(question, k=3):
        context += f"[{doc.metadata['title']}]\n{doc.page_content}\n\n"

    prompt = f"""Answer the question using only the notes below.
Cite the section title you use.
If the notes do not contain the answer, say "Not found in your notes."

Notes:
{context}
Question: {question}"""

    return {"question": question, "answer": llm.invoke(prompt).content}


@app.get("/")
def home():
    return FileResponse("index.html")
