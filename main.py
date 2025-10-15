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
    def _load(ctx: inngest.Context):
        pass
    # def upsert()

app = FastAPI()

@app.get("/")
async def home():
    return {"message": "Hello World!"}


inngest.fast_api.serve(app, inngest_client, [ingest_pdf])