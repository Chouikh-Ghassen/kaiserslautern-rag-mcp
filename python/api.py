import os
import shutil
from collections import Counter
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_chroma import Chroma
from langchain_community.document_loaders import PyPDFLoader, TextLoader, CSVLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain.memory import ConversationBufferMemory
from langchain.chains import ConversationalRetrievalChain

# ── config ──────────────────────────────────────────────────────────────────
load_dotenv(override=True)
os.environ["OPENAI_API_KEY"] = os.getenv("OPENAI_API_KEY", "your-key-if-not-using-env")

MODEL = "gpt-4o-mini"
DB_NAME = "vector_Kaiserslautern_db"

FOLDERS = [
    "Data/contacts",
    "Data/extra",
    "Data/klausur",
    "Data/professoren",
    "Data/Termin",
    "Data/Vorpraktikum",
]


# ── build / load vectorstore ─────────────────────────────────────────────────
def load_documents():
    documents = []
    for folder in FOLDERS:
        if not os.path.exists(folder):
            continue
        doc_type = os.path.basename(folder)
        for root, _, files in os.walk(folder):
            if ".ipynb_checkpoints" in root:
                continue
            for file in files:
                path = os.path.join(root, file)
                try:
                    if file.endswith(".pdf"):
                        loader = PyPDFLoader(path)
                    elif file.endswith((".md", ".txt", ".json")):
                        loader = TextLoader(path, encoding="utf-8")
                    elif file.endswith(".csv"):
                        loader = CSVLoader(file_path=path, encoding="utf-8")
                    else:
                        continue
                    docs = loader.load()
                    for doc in docs:
                        doc.metadata["doc_type"] = doc_type
                    documents.extend(docs)
                except Exception as e:
                    print(f"Error loading {path}: {e}")
    return documents


def build_vectorstore(documents):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        separators=["\n\n", "\n", " ", ""],
    )
    chunks = splitter.split_documents(documents)

    if os.path.exists(DB_NAME):
        shutil.rmtree(DB_NAME, ignore_errors=True)

    embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
    vectorstore = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=DB_NAME,
    )
    print(f"Vectorstore ready: {vectorstore._collection.count()} chunks")
    return vectorstore


print("Loading documents and building vectorstore...")
_documents = load_documents()
_vectorstore = build_vectorstore(_documents)
_memory = ConversationBufferMemory(memory_key="chat_history", return_messages=True)
_retriever = _vectorstore.as_retriever(search_kwargs={"k": 8})
_llm = ChatOpenAI(temperature=0.7, model_name=MODEL)

_chain = ConversationalRetrievalChain.from_llm(
    llm=_llm,
    retriever=_retriever,
    memory=_memory,
)

# ── FastAPI app ──────────────────────────────────────────────────────────────
app = FastAPI(title="Kaiserslautern RAG API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class QuestionRequest(BaseModel):
    question: str


class AnswerResponse(BaseModel):
    answer: str
    question: str


@app.get("/health")
def health():
    return {"status": "ok", "model": MODEL, "chunks": _vectorstore._collection.count()}


@app.post("/ask", response_model=AnswerResponse)
def ask(body: QuestionRequest):
    result = _chain.invoke({"question": body.question})
    return AnswerResponse(answer=result["answer"], question=body.question)


@app.post("/reset")
def reset_memory():
    """Clear conversation history — useful between sessions."""
    _memory.clear()
    return {"status": "memory cleared"}


# ── run locally ──────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)