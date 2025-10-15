import logging
from fastapi import FastAPI
from dotenv import load_dotenv
import os
import inngest
import inngest.fast_api
from inngest.experimental import ai
import logging
from data_processor import read_and_chunk_pdf, get_embedding
from vector_db import QDrantStorage
from models import ReadChunkResult, UpsertResult, SearchResult, QueryResult
import uuid
import google.generativeai as genai

load_dotenv()

genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))

inngest_client = inngest.Inngest(
    app_id="esrl_app",
    logger=logging.getLogger("uvicorn"),
    is_production=False,
    serializer=inngest.PydanticSerializer(),
)


@inngest_client.create_function(
    fn_id="esrl: ingest pdf",
    trigger=inngest.TriggerEvent(event="esrl/ingest_pdf"),

)
async def ingest_pdf(ctx:inngest.Context):
    def _read_and_chunk_pdf(ctx: inngest.Context) -> ReadChunkResult:
        pdf_path = ctx.event.data["pdf_path"]
        source_id = ctx.event.data.get("source_id", pdf_path)
        chunks = read_and_chunk_pdf(pdf_path)
        return ReadChunkResult(chunks=chunks, source_id=source_id)

    def _get_embedding(ctx: inngest.Context, chunks_and_source: ReadChunkResult) -> list:
        embeddings = get_embedding(chunks_and_source.chunks)
        return embeddings
    
    def _upsert(ctx: inngest.Context, chunks_and_source: ReadChunkResult, vectors: list) -> UpsertResult:
        chunks = chunks_and_source.chunks
        source_id = chunks_and_source.source_id
        ids = [str(uuid.uuid5(uuid.NAMESPACE_URL, f"{source_id}-{i}")) for i in range(len(chunks))]
        payloads = [{"text": chunk, "source": source_id} for chunk in chunks]
        db = QDrantStorage()
        db.upsert(ids, vectors, payloads)
        return UpsertResult(ingested=len(chunks))

    chunks = await ctx.step.run("read_and_chunk_pdf", lambda: _read_and_chunk_pdf(ctx), output_type=ReadChunkResult)
    vectors = await ctx.step.run("get_embedding", lambda: _get_embedding(ctx, chunks), output_type=list)
    ingested = await ctx.step.run("upsert", lambda: _upsert(ctx, chunks, vectors), output_type=UpsertResult)
    return ingested.model_dump()

@inngest_client.create_function(
    fn_id="esrl: query pdf",
    trigger=inngest.TriggerEvent(event="esrl/query_pdf"),
)
async def query_pdf(ctx: inngest.Context):
    def _search(question: str, top_k: int = 5) -> SearchResult:
        query_vector = get_embedding([question])[0]
        store = QDrantStorage()
        found = store.search(query_vector, top_k=top_k)
        return SearchResult(contexts=found["contexts"], sources=found["sources"])
    
    question = ctx.event.data["question"]
    top_k = ctx.event.data.get("top_k", 5)

    found = await ctx.step.run("embed_and_search", lambda: _search(question, top_k), output_type=SearchResult)

    content = "\n\n".join(f"- {c}" for c in found.contexts)
    
    user_content = (
        "Use the following pieces of context to answer the question at the end. "
        # "If you don't know the answer, just say that you don't know, don't try to make up an answer. "        
        f"Context:\n{content}\n\n"
        f"Question: {question}\n"
        "Answer in a concise manner using the context provided."
    )

    def _generate_answer(user_content: str) -> str:
        model = genai.GenerativeModel('gemini-2.5-flash')
        system_prompt = "You are a helpful assistant that helps people find information. You answer questions based on the provided context."
        full_prompt = f"{system_prompt}\n\n{user_content}"
        
        response = model.generate_content(
            full_prompt,
            generation_config=genai.types.GenerationConfig(
                max_output_tokens=1024,
                temperature=0.2,
            )
        )
        return response.text.strip()

    answer = await ctx.step.run("llm-answer", lambda: _generate_answer(user_content), output_type=str)
    return {"answer": answer, "sources": found.sources, "num_contexts": len(found.contexts)}


app = FastAPI()

@app.get("/")
async def home():
    return {"message": "Hello World!"}


inngest.fast_api.serve(app, inngest_client, [ingest_pdf, query_pdf])