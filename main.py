import logging
from fastapi import FastAPI
from dotenv import load_dotenv
import os
import inngest
import inngest.fast_api
from inngest.experimental import ai
import logging 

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
    return {"message": "PDF Ingested"}

app = FastAPI()

@app.get("/")
async def home():
    return {"message": "Hello World!"}


inngest.fast_api.serve(app, inngest_client, [ingest_pdf])