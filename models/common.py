from pydantic import BaseModel
from typing import List

class ReadChunkResult(BaseModel):
    chunks: list[str]
    source_id: str

class UpsertResult(BaseModel):
    ingested: int
    success: bool = True

class SearchResult(BaseModel):
    contexts: List[str]
    sources: List[str]

class QueryResult(BaseModel):
    answer: str
    sources: List[str]
