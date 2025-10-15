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

load_dotenv()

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

app = FastAPI()

@app.get("/")
async def home():
    return {"message": "Hello World!"}


inngest.fast_api.serve(app, inngest_client, [ingest_pdf])