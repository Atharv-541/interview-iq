# InterviewIQ

Ask questions from your PDF study notes and get answers with page citations.

## How it works

1. Loads PDFs and splits them into chunks
2. Removes duplicate and near-empty chunks
3. Converts chunks into embeddings (all-MiniLM-L6-v2)
4. Retrieves the 4 closest chunks for a question
5. An LLM on Groq answers using those chunks

## Tech stack

Python, LangChain, Hugging Face, Groq, FastAPI

## Run it

```
pip install -r requirements.txt
python -m uvicorn api:app
```

Put your PDFs in a `data` folder and add `GROQ\\\_API\\\_KEY` to a `.env` file.
Then open http://127.0.0.1:8000/docs





\*\*Live demo:\*\* https://interview-iq-3ztg.onrender.com (uses short sample notes; may take a minute to wake)

