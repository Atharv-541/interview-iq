from pathlib import Path
from langchain_community.document_loaders import PyPDFLoader

pages = []
for pdf in Path("data").rglob("*.pdf"):
    pages += PyPDFLoader(str(pdf)).load()

print("Pages loaded:", len(pages))
if pages:
    print(pages[0].page_content[:500])



from langchain_text_splitters import RecursiveCharacterTextSplitter

splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
chunks = splitter.split_documents(pages)

print("Chunks created:", len(chunks))