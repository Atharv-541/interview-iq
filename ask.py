import re
from pathlib import Path

from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFLoader
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_groq import ChatGroq
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

load_dotenv()

pages = []
for pdf in Path("data").rglob("*.pdf"):
    pages += PyPDFLoader(str(pdf)).load()

splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
unique = {}
for chunk in splitter.split_documents(pages):
    text = chunk.page_content.strip()
    if len(re.sub(r"http\S+", "", text)) > 100:
        unique[text] = chunk
chunks = list(unique.values())

embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
print("Embedding", len(chunks), "chunks, please wait...")
store = InMemoryVectorStore.from_documents(chunks, embeddings)

llm = ChatGroq(model="openai/gpt-oss-20b", temperature=0)

while True:
    question = input("\nAsk a question (or type exit): ")
    if question == "exit":
        break

    context = ""
    for doc in store.similarity_search(question, k=4):
        name = Path(doc.metadata["source"]).name
        page = doc.metadata["page"] + 1
        context += f"[{name}, page {page}]\n{doc.page_content}\n\n"

    prompt = f"""Answer the question using only the notes below.
Cite the file name and page for what you use.
If the notes do not contain the answer, say "Not found in your notes."

Notes:
{context}
Question: {question}"""

    print("\n" + llm.invoke(prompt).content)