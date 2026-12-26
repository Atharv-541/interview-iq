from langchain_huggingface import HuggingFaceEmbeddings

model = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)

vector = model.embed_query("How do we avoid overfitting?")

print("Numbers in the vector:", len(vector))
print(vector[:5])