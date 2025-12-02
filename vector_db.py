import os
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, Filter, FieldCondition, MatchValue, PayloadSchemaType

class QdrantStorage:
    def __init__(self, collection="docs", dim=384):
        # === Option 1: Cloud Qdrant (reads from env vars) ===
        qdrant_url = os.getenv("QDRANT_URL", "http://localhost:6333")
        qdrant_api_key = os.getenv("QDRANT_API_KEY")
        
        if qdrant_api_key:
            # Qdrant Cloud
            self.client = QdrantClient(url=qdrant_url, api_key=qdrant_api_key, timeout=30)
        else:
            # Local Qdrant (Docker)
            self.client = QdrantClient(url=qdrant_url, timeout=30)
        
        # === Option 2: Local only (old code, uncomment to use) ===
        # self.client = QdrantClient(url="http://localhost:6333", timeout=30)
        
        self.collection = collection
        if not self.client.collection_exists(self.collection):
            self.client.create_collection(
                collection_name=self.collection,
                vectors_config=VectorParams(size=dim, distance=Distance.COSINE),
            )
            # Create index on "source" field for filtering (required by Qdrant Cloud)
            self.client.create_payload_index(
                collection_name=self.collection,
                field_name="source",
                field_schema=PayloadSchemaType.KEYWORD,
            )

    def upsert(self, ids, vectors, payloads):
        points = [PointStruct(id=ids[i], vector=vectors[i], payload=payloads[i]) for i in range(len(ids))]
        self.client.upsert(self.collection, points=points)
        
    def search(self, query_vector, top_k: int = 5, source_id: str = None):
        query_filter = None
        if source_id:
            query_filter = Filter(
                must=[FieldCondition(key="source", match=MatchValue(value=source_id))]
            )
        
        results = self.client.query_points(
            collection_name=self.collection,
            query=query_vector,
            query_filter=query_filter,
            with_payload=True,
            limit=top_k,
        ).points
        contexts = []
        sources = set()

        for r in results:
            payload = getattr(r, "payload", None) or {}
            text=payload.get("text", "")
            source=payload.get("source", "")
            if text:
                contexts.append(text)
                sources.add(source)

        return {"contexts": contexts, "sources": list(sources)}