from openai import OpenAI
from dotenv import load_dotenv
from llama_index.core.node_parser import SentenceSplitter
from llama_index.readers.file import PDFReader
import google.generativeai as genai
import os

load_dotenv()

genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))

EMBEDDING_MODEL = "text-embedding-004"
EMBEDDING_DIM = 768

# client = OpenAI()

# EMBEDDING_MODEL = "text-embedding-3-large"
# EMBEDDING_DIM = 3072



splitter = SentenceSplitter(chunk_size=1000, chunk_overlap=200)

def read_and_chunk_pdf(path: str) -> list:
    reader = PDFReader()
    docs = reader.load_data(file=path)
    texts = [d.text for d in docs if getattr(d, 'text', None)]
    chunks = []
    for t in texts:
        chunks.extend(splitter.split_text(t))
    return chunks

def get_embedding(texts) -> list:
    # res = client.embeddings.create(
    #     input=texts,
    #     model=EMBEDDING_MODEL,
    #     dimensions=EMBEDDING_DIM
    # )
    # return [r.embedding for r in res.data]
    
    if isinstance(texts, str):
        texts = [texts]
    
    embeddings = []
    for text in texts:
        res = genai.embed_content(
            model=EMBEDDING_MODEL,
            content=text,
            task_type="retrieval_document"
        )
        embeddings.append(res['embedding'])
    
    return embeddings

def extract_full_text(path: str) -> str:
    """Read full PDF text without chunking (for video script generation)."""
    reader = PDFReader()
    docs = reader.load_data(file=path)
    texts = [d.text for d in docs if getattr(d, 'text', None)]
    return "\n\n".join(texts)

class PDFProcessor:
    def read_and_chunk(self, path):
        return read_and_chunk_pdf(path)

    def embed(self, text):
        return get_embedding(text)

    def extract_full_text(self, path):
        return extract_full_text(path)
