from qdrant_client import QdrantClient
from qdrant_client.models import VectorParams, Distance, PointStruct

class QDrantStorage:
    def __init__(self, url="http://localhost:6333", collection="docs", dim=3072):
        self.client = QdrantClient(url=url, timeout=25)
        self.collection = collection
        if not self.client.collection_exists(collection_name=collection):
            self.client.create_collection(
                collection_name=collection,
                vectors_config=VectorParams(size=dim, distance=Distance.COSINE)
            )

    def upsert(self, ids, vectors, payloads):
        points = [PointStruct(id=id, vector=vector, payload=payload) for id, vector, payload in zip(ids, vectors, payloads)]
        self.client.upsert(collection_name=self.collection, points=points)

    def search(self, query_vector, top_k=5):
        res = self.client.search(
            collection_name=self.collection,
            query_vector=query_vector,
            limit=top_k,
        )

        contexts = []
        sources = []

        for r in res:
            payload = getattr(r, 'payload', {})
            context = payload.get('text', '')
            source = payload.get('source', '')
            if context:
                contexts.append(context)
            if source:
                sources.append(source)

        return {"contexts": contexts, "sources": sources}